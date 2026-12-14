# 端到端演示：Pod → 内核资源瓶颈下钻（K8s 只读观测）

> 演示日期：2026-12-14 17:50–19:23 UTC（2026-12-15 本地）· 留档：2026-12-15
> 对应验收：[TuxBuddy#9](https://github.com/TuxBuddy/TuxBuddy/issues/9) 验收①（K8s Observation-only Boundary）与
> [TuxBuddy#15](https://github.com/TuxBuddy/TuxBuddy/issues/15) 验收①（Unified CPU / Off-CPU Profiling）——
> 对账结论：**两者卡的是同一次演示**，本记录同时作为两者的收口证据。
> 判据链定义见 [pod-to-kernel-drilldown.md](../pod-to-kernel-drilldown.md)（§3 工作流）。

## 1. 判据对照（先说结论）

| 验收 | 判据 | 本次结果 |
| --- | --- | --- |
| #9① | 从一个 Pod 异常可下钻到具体内核资源瓶颈（限流/内存压力/IO/重传，四类至少一类） | **达成**：命中**限流**类；身份链四环（k8sreport → CRI/CSS 富化 → 容器维度指标 → resource_id 贯通）全部有可查证据（§5.1–§5.2） |
| #15① | 「业务慢但 CPU 不高」场景可用 Off-CPU + Throttling 证据定位到根因候选 | **达成**：业务慢（wall ≈9.4× CPU 目标）+ 节点 CPU ≈4% + 节流 90% + Off-CPU Top-K 命中该 Pod → 根因候选 = **cgroup CPU 配额过低（100m）导致 CFS 节流**（§5.3） |

## 2. 环境拓扑

```
macOS arm64 宿主机
├── Docker Desktop（docker 29.9.3）
├── kind 集群 epic-drill（kind v1.37.0 节点镜像；节点内核 7.0.14-linuxkit，
│   containerd 2.3.4；单 control-plane 节点，同时作 worker）
│   └── Pod epic-demo/slow-api（注入负载，见 §3）
│   └── manage-agent（linux/arm64 构建，源码 main@90a6ce5）
│       运行于节点容器 /opt/manage-agent，HTTP 控制面模式
│       ├── 插件 os_monitor（cgroup 节流证据 + 容器维度指标，15s 周期）
│       ├── 二进制 ebpf_sensor（诊断任务路径按需挂载 offcpu 探针）
│       └── k8sreport：本地 CRI socket（/run/containerd/containerd.sock）
│           + Node API（https://127.0.0.1:6443，SA token 仅存节点侧，
│           RBAC 仅 get/list nodes）
└── 控制面 manage-service（源码构建镜像 ghcr.io/tuxbuddy/manage-service:epic-drill，
    compose 项目 epic-drill，端口 18095，SQLite，SERVER_MODE=release，
    MIGRATION_MODE=auto）
    └── 项目 epic-drill（project_id=1）；agent_id=2（agent_uuid d1b2c496…d088）
```

凭据边界（组织不变量，本次实测遵守）：控制面**零 kubeconfig**；Node API 的
ServiceAccount token 只写入节点容器 `/opt/manage-agent/data/node-token`（0600），
从不出现在任何上报负载或控制面存储中；上报 DTO 无凭据字段。

## 3. 注入方式

Pod `epic-demo/slow-api`（镜像 python:3.12-alpine，`resources.limits.cpu=100m`），
负载刻意构造「业务慢但 CPU 不高」：

- **4 线程**，每线程每轮做 **150ms CPU 时间**突发（`time.thread_time()` 计量，模拟请求处理），
  随后 `time.sleep(36)`（业务等待期）；
- 100m 配额被 4 线程共享 → 每次突发被 CFS 配额节流拉长：**实测 wall 1397–1493ms
  vs CPU 目标 150ms（≈9.4× 变慢）**，而节点 CPU 仅 3.6–4.1% → 「业务慢但 CPU 不高」；
- 36s 的长等待让该进程进入**全局 Off-CPU Top-16**（见 §5.3 的 Top-K 截断说明）。

负载演进（如实记录）：v1 单线程 150ms 墙钟突发 + 350ms 睡眠（节流证据已可命中，
但 Off-CPU Top-K 排不进）→ v2 四线程同款（仍排不进）→ **v3 改为 CPU 时间突发 +
36s 等待**后 Off-CPU Top-K 命中。三轮的节流事件均持续入库。

## 4. 时间线（UTC）

| 时刻 | 事件 |
| --- | --- |
| 17:50:09 | kind 集群 `epic-drill` 创建 |
| 18:03:52 | 演示开始；控制面 compose 栈（epic-drill 项目）就绪，`/health` ok |
| 18:16:27 | manage-agent 在节点内注册成功（agent_id=2，一次性注册令牌 mrt_） |
| 18:17:11 | slow-api v1 Running；节流证据开始积累 |
| 18:21:57 | **发现缺口①**：ghcr `manage-service:latest`（2026-12-13 构建）早于 manage-service#40，`k8s-resources` 路由缺失 → 从源码构建镜像 |
| 18:22:17 | 首条 `cpu.throttling` 内核事件入库（kind=cpu.throttling，quality=valid） |
| 18:28:18 | **发现缺口②并修复**：`k8s-resources` 仅注册在 agent 专用监听器，仅连主监听器的 agent 恒 404（与 manage-service#74 同类）→ 主监听器补注册 + 回归测试后重启 |
| 18:28:40 | 首次 k8s 元数据上报成功：10 容器 + Node API `api_status=ok` |
| 18:31:55 | 诊断任务 #1（sched_offcpu，60s）创建；18:33:08 探针挂载（租约 acquired）；~18:36 成功回执（unload_confirmed=true）——但 Off-CPU Top-16 未含 slow-api（Top-K 截断，见 §7） |
| 18:45:40 | slow-api v2（四线程）Running；诊断任务 #2 → 18:47:30 成功，仍未进 Top-K |
| 19:10:46 | slow-api v3（CPU 时间突发 + 36s 等待）Running |
| 19:11:39 | 诊断任务 #3 创建；采样窗 19:11:42–19:12:57（6×15s）；19:13:26 成功 |
| 19:12:12 / 19:12:57 | **slow-api python 线程进入 offcpu.stacks Top-16**（带完整容器标签） |
| 19:12:38–19:23:08 | 最终容器的 `cpu.throttling` 事件连续 11 条（85.1–94.0%） |
| 19:15:09 | Pod cgroup 直读取证：nr_periods 510 / nr_throttled 462（90.6%）/ throttled_usec 32,110,061 |
| 19:23:08 | 最后一条节流事件；演示证据采集完成 |

## 5. 采集到的证据

### 5.1 身份关联链（四环，逐环可查）

**环 1 · k8sreport 只读采集 → 控制面资源行**（`POST /api/v1/agents/2/k8s-resources`，30s 周期替换语义）：

- `container.instance` 行（10 条，含 slow-api）：
  ```
  id: container-d1b2c496b3a54b4db55663dc274bd088-c1006eec0016f6ac446cdcf27ac352893bae00d2b84a8993512d8ab63781d45e
  labels: pod.name=slow-api  namespace=epic-demo
          pod.uid=7c41c5b3-5f1f-4d69-ba74-548302373a28
          host_id=d1b2c496b3a54b4db55663dc274bd088（= agent_uuid）
          sandbox_id=96583d97…  image=sha256:14dd6748…
  ```
- `k8s.node` 行（Node API 只读，`api_status=ok`）：
  ```
  id: 34080175-6297-4900-b6f4-6184e9944db8（Node UID）
  kubelet_version=v1.37.0  capacity.cpu=12  capacity.memory=8124192Ki
  kubernetes.io/hostname=epic-drill-control-plane
  ```
- 节点侧 agent 日志（每 30s 一条）：
  `k8s resources uploaded containers=10 containers_supported=true node_api=true`

**环 2 · CRI/CSS 富化**（ebpf-sensor 诊断任务内实测）：

```
cri.status: enabled=true  socket=/run/containerd/containerd.sock
            pid_source=bpf-cgroup-id  entry_ttl_s=30
lease.status: phase=acquired  owner=manage-agent/ebpf-sensor
              path=/run/system-monitor-probe/probe.lease
```

`pid_source=bpf-cgroup-id` 即 [pod-to-kernel-drilldown.md](../pod-to-kernel-drilldown.md) §1
「私有 pid namespace 经 BPF pid→cgroup id 通路」——事件 pid 不依赖 `/proc` 翻译。

**环 3 · 容器维度指标**（os-monitor → 控制面指标面）：

- 指标 `container_cpu_throttled` 的 `container_id` 标签值集合**精确包含**
  `c1006eec0016f6ac446cdcf27ac352893bae00d2b84a8993512d8ab63781d45e`；
- 该序列窗口值 88.3% / 93.3% / 100% / 97% / 95% / 91%（1m 桶，`coverage.sampled_rows=12`，未截断）；
- 同族：`container_cpu_usage`（配额归一）、`container_mem_used/limit`、`container_rx/tx_bytes` 等
  （`GET /api/v1/projects/1/metrics/names` 可枚举）。

**环 4 · resource_id 贯通**：

- 稳定资源行可按 id 解析：`GET /api/v1/resources/container-d1b2c496…-c1006eec…` → 200，返回上述全部 labels；
- 节流事件行：`resource_id=res_epic_drill_control_plane`（主机级）+ `labels.container_id=c1006eec…`
  （容器级 join 键）——**join 路径 = 事件 labels.container_id ↔ container.instance id 后缀**，
  即「resource_id 主机锚定 + container_id 容器定位」两级贯通；
- 指标标签、Off-CPU 栈条目、资源行三处的 container_id **逐字一致**（64-hex）。

### 5.2 内核瓶颈信号：限流（四类命中其一）

**控制面内核事件面**（`GET /api/v1/projects/1/bpf/kernel-events?kind=cpu.throttling`）：

- 演示窗口合计 **98 条** `cpu.throttling`（18:22:17 → 19:23:08；49 条 pod 级 + 49 条容器级，
  跨 3 代容器）；最终容器 11 条连续事件：

  | observed_at (UTC) | value (%) |
  | --- | --- |
  | 19:12:38 | 89.7 |
  | 19:13:38 | 91.8 |
  | 19:14:38 | 88.9 |
  | 19:15:48 | 87.0 |
  | 19:16:58 | 89.7 |
  | 19:17:58 | 85.1 |
  | 19:18:58 | 91.3 |
  | 19:19:58 | 90.4 |
  | 19:21:08 | 94.0 |
  | 19:22:08 | 91.5 |
  | 19:23:08 | 89.7 |

- 单条事件全字段（id=…，`quality=valid`，`source=manage-agent/os_monitor`，schema bpf-event/v1）：
  ```
  kind=cpu.throttling  value=89.7  unit=percent  window=1m
  resource_id=res_epic_drill_control_plane  agent_id=2
  labels: cgroup=/sys/fs/cgroup/kubelet.slice/…/cri-containerd-c1006eec….scope
          cgroup_version=v2  container_id=c1006eec0016…（64-hex）
          nr_periods_delta=126  nr_throttled_delta=113  throttled_usec_delta=8207353
  observed_at=2026-12-14T19:12:38Z  ingested_at=+10s
  ```

**Pod cgroup 直读交叉验证**（`kubectl exec` 读 `/sys/fs/cgroup/cpu.stat`，19:15:09）：

```
nr_periods 510
nr_throttled 462        ← 90.6% 的配额周期被节流
throttled_usec 32110061
```

**业务侧表现**（Pod 日志，v3 负载）：

```
thread0 req=7 cpu_target_ms=150 wall_ms=1397
thread1 req=7 cpu_target_ms=150 wall_ms=1397
thread3 req=8 cpu_target_ms=150 wall_ms=1478   ← 150ms CPU 被拉长到 ~1.4s
```

**节点侧反证（CPU 不高）**：`cpu_usage` 同窗口 3.58–4.12%（8 核聚合均值），
`load1` 0.41–2.63 —— 节点空闲而容器内业务慢 9×，与限流信号互相印证。

### 5.3 Off-CPU 证据（#15 的 Off-CPU 半边）

**载体**：控制面诊断任务 `GET /api/v1/diagnosis-tasks/3`
（template=`sched_offcpu`，medium 风险 `approved=true`，duration=60s，
agent 按白名单模板挂载 `-probe offcpu -ttl 90s`，经本地策略 `diagnosis.probe` 检查）：

- 状态 `succeeded`，`actual_runtime_ms=100031`，**`unload_confirmed=true`**（探针确认卸载）；
- 6 个 15s 采样窗，每窗 Top-16 阻塞栈；`stack_quality=valid`，
  `wait_class` 分布：interruptible 89 / other 7（无 uninterruptible → 排除 IO/锁阻塞嫌疑）；
- **slow-api 命中 5 条**（19:12:12 ×3、19:12:57 ×2），单条形态：

  ```
  comm=python3  pid=50489/50488/50469/50490
  count=1  total_ns=36,000,000,000+（36.0s，单次完整 sleep）
  wait_class=interruptible（clock_nanosleep 路径）
  stack: el0t_64_sync → el0_svc → __arm64_sys_clock_nanosleep
         → hrtimer_nanosleep → do_nanosleep → schedule
  容器标签: container_id=c1006eec0016…  pod_name=slow-api
            namespace=epic-demo  pod_uid=7c41c5b3-…
  ```

- `top_stacks`（控制面内联，取末窗前 10）中 **python3/slow-api 占据第 5、6 位**
  （36.0s，interruptible），排在 manage-agent、containerd-shim 等系统进程之间。

**根因候选推理（#15① 的「定位」）**：

1. 业务慢：wall ≈1400ms vs CPU 目标 150ms（≈9.4×）；
2. CPU 不高：节点 cpu_usage ≈4%、load1 < 1；
3. Off-CPU：slow-api 的离 CPU 时间是 **interruptible 的业务 sleep**（非 D-state、
   非锁等待、非 IO 等待——wait_class 分布无 uninterruptible）→ 排除磁盘/锁竞争；
4. Throttling：cgroup `nr_throttled/nr_periods=90.6%`，容器级事件 85–94%，
   `throttled_usec` 持续累计；
5. → **根因候选：`limits.cpu=100m` 配额过低，4 线程共享下每次 150ms CPU 突发
   必然撞上 CFS 配额墙**。修复方向即闭环 §3 样例所述「上调该 cgroup 配额」。

## 6. 结论

- **#9 验收① 达成**：真实 K8s 节点（kind，containerd CRI）上，从 Pod 异常
  （业务慢 9×）经完整身份链（k8sreport 只读采集 → CRI/CSS 富化 → 容器维度指标 →
  resource_id 贯通）下钻到内核瓶颈信号（**限流**类，cpu.throttling 85–94% +
  cgroup 直读 90.6%），全部证据带时间戳与 quality 标注、可按 API 复查；
- **#15 验收① 达成**：同一场景下 Off-CPU（诊断任务，Top-K 命中该 Pod，
  wait_class 分级 + 完整阻塞栈 + 探针卸载确认）与 Throttling（事件 + 指标 +
  cgroup 直读）联合定位到根因候选——cgroup CPU 配额过低导致 CFS 节流；
- 只读边界实测遵守：控制面无 kubeconfig，Node API 凭据仅在节点侧，全部上报
  负载无凭据字段，诊断探针经一次性审批 + 本地策略双闸 + TTL 到期卸载。

## 7. 诚实缺口（哪环没打通 / 为什么）

1. **四类信号只命中「限流」一类**：内存压力 / IO / 网络三类本次未注入对应压力
   （判据只要求四类至少一类，故不构成阻塞）；三类的采集面在
   [pod-to-kernel-drilldown.md](../pod-to-kernel-drilldown.md) §2 标注为已落地，
   但**本次演示未实测**。
2. **常驻 ebpf-sensor 事件流未走控制面**：本次 Off-CPU 证据经**诊断任务路径**
   （受控、带审批与 TTL）回传内联证据；`-probe` 常驻模式的 stdout JSON Lines
   → 遥测管道的常驻接线本次未验证。控制面 `bpf_kernel_events` 里本次只有
   `cpu.throttling`（os-monitor data_type=42 路径），无 `sched.runqlat` 等
   常驻探针事件——**常驻事件流是演示后的独立缺口**，不假装已打通。
3. **`GET /bpf/kinds` 返回空**：该端点枚举的是**直方图** kind
   （`HistogramKinds`），本次没有直方图批次入库（无常驻 sensor 上报），故为空；
   内核**事件**面正常（`kernel-events` 98 条）。非故障，但接口语义易误读。
4. **Off-CPU Top-K 是全局 Top-16，有截断**：本机（Docker Desktop VM，
   多租户进程）截断线约 30s/15s 窗——短睡眠业务进程排不进（v1/v2 负载两轮
   实证）。此外 **CFS 节流的 runnable 等待不进 Off-CPU 统计**
   （切出时 `prev_state=TASK_RUNNING` 按 preempt 计数，探针设计如此），
   所以「节流等待时长」只能由 cgroup `cpu.stat` 承载，Off-CPU 承载的是
   「业务时间去哪了」——两者互补而非重复。
5. **演示中修掉的两个控制面缺口**（均已随本次修复提交）：
   - ghcr `manage-service:latest` 镜像滞后于源码（缺 #40 路由）——本次从源码构建；
   - `k8s-resources` 仅注册在 agent 专用监听器，主监听器 404
     （与 #74 同类缺陷）——已补主监听器注册 + 回归测试
     `TestAgentK8sResourcesDualListener`。
6. **单节点、单 Pod、SQLite 控制面**：多集群 / 多节点 / MySQL·ClickHouse 分层
   未覆盖；Node UID 桥接（无 Node API 时的 `k8snode-<uuid>` 降级路径）本次未触发
   （Node API 配置成功）。
7. **诊断任务依赖 `enable_ops: true`**：该门控缺省关闭，演示中显式开启；
   默认部署下 #15 的诊断路径不可用——这是既有设计（高危远程执行面显式开启），
   但部署文档需知情。

## 8. 复现要点（关键命令）

```bash
# 1) kind + 控制面（源码镜像）+ 节点内 agent —— 见本记录 §2 拓扑
# 2) 注入负载（§3），等待节流证据积累
# 3) 身份链核查
curl -H "Authorization: Bearer $ADMIN_TOKEN" \
  "http://127.0.0.1:18095/api/v1/resources?kind=container.instance"
curl -H "Authorization: Bearer $ADMIN_TOKEN" \
  "http://127.0.0.1:18095/api/v1/projects/1/bpf/kernel-events?kind=cpu.throttling"
# 4) Off-CPU 诊断（approved=true 为 medium 风险必需）
curl -X POST -H "Authorization: Bearer $ADMIN_TOKEN" -H 'Content-Type: application/json' \
  -d '{"agent_id":2,"template":"sched_offcpu","duration_sec":60,"approved":true}' \
  "http://127.0.0.1:18095/api/v1/projects/1/diagnosis-tasks"
# 5) 取证后清理
kind delete cluster --name epic-drill
docker compose -p epic-drill --env-file <env> -f compose.yaml down
```

清理确认（2026-12-14 19:2x UTC 后执行）：kind 集群 `epic-drill` 已删除、
compose 项目 `epic-drill` 已 down、节点内 agent/探针随容器销毁
（BPF 程序由内核随进程回收）。
