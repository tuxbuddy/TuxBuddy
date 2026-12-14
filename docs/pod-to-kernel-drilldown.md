# Pod → 内核资源瓶颈下钻链路（K8s 只读观测，TuxBuddy#9 验收① 判据链）

> 状态：链路映射生效中 · 2026-12-15 建立 · **验收①已达成**（2026-12-15 kind 实测，
> 演示记录见 [demos/2026-12-15-pod-to-kernel-drilldown.md](./demos/2026-12-15-pod-to-kernel-drilldown.md)）
>
> 对应 [TuxBuddy#9](https://github.com/TuxBuddy/TuxBuddy/issues/9) 验收项①「从一个 Pod 异常可下钻到具体内核资源瓶颈（限流/内存压力/IO/重传）」。
> 本文只定义**判据链路**（现象 → 关联键 → 内核信号 → 证据），逐信号落地状态如实标注；
> 只读边界的机器可读背书见 [capability-contract.md](./specs/capability-contract.md) §9.1（验收项②，已达成）。

## 1. 身份关联链（下钻的前提）

```
Cluster UID / Node UID / Pod UID / Container ID / cgroup id / Host ID
```

| 关联环节 | 提供方 | 机制 | 状态 |
| --- | --- | --- | --- |
| Pod/Container 元数据 → 节点 | manage-agent `internal/k8sreport` | 节点侧只读采集：本地 CRI socket（容器→Pod/namespace/QoS）+ 可选 Node API（只读 RBAC）；控制面零 kubeconfig（manage-service#40，已关闭） | 已落地 |
| Container → cgroup | manage-agent ebpf-sensor CRI/CSS 富化 | cgroup CSS 缓存 + CRI 元数据，五探针（sched/blockio/fs/tcp/oom）事件带容器归属；私有 pid namespace 经 BPF pid→cgroup id 通路修复（#61、容器富化修复） | 已落地 |
| procfs 指标 → 容器 | manage-agent plugins/os-monitor `collector/container` | cgroup/netns 归属，有界容器标签（manage-agent#69，已关闭） | 已落地 |
| 节点 ↔ 控制面统一身份 | manage-service Resource Contract | 稳定 resource_id 贯通任务与证据（`k8s.node` / `container.instance` kinds） | 已落地 |

凭据边界（组织不变量）：凭据只在节点侧读取；上报负载不含凭据字段；Provider 契约结构性只有 `List`/`Get`。

## 2. 四类典型瓶颈的下钻映射

现象（Pod 异常）→ 关联键 → 内核信号。信号命名即 [bpf-event/v1 契约](https://github.com/TuxBuddy/system-monitor/blob/main/docs/superpowers/specs/2026-12-12-bpf-event-schema.json) kind 或遥测 `data_type`。

### 2.1 CPU 限流（「Pod 慢但节点 CPU 空闲」）

| 层 | 信号 | 来源 | 状态 |
| --- | --- | --- | --- |
| cgroup 配额层 | `cpu.throttling`（nr_throttled/throttled_usec，逐 cgroup） | manage-agent os-monitor cgroup `cpu.stat`，data_type=42 上报（manage-service#47） | 已落地 |
| 调度层 | `sched.runqlat`（运行队列延迟）、`sched.wakeup_latency`、`sched.migrations`（均带容器归属） | ebpf-sensor sched 探针族 | 已落地 |
| 进程视角 | 进程级 Top-K（CPU/内存快照） | manage-agent topk 上报面（manage-service#54） | 已落地 |
| PSI（压力失速） | `psi.cpu` | — | 未落地；[manage-agent#70](https://github.com/TuxBuddy/manage-agent/issues/70) 已关（ff46bb5，kernel-monitor procfs 补面）但**交付物不含 `psi.*`**，仍待新 issue 评估 |

### 2.2 内存压力（OOM / 回收 / 缺页）

| 层 | 信号 | 来源 | 状态 |
| --- | --- | --- | --- |
| OOM 事件 | `memory.oom`（含容器归属） | ebpf-sensor oom 探针 | 已落地 |
| 直接回收 | `memory.direct_reclaim`、`memory.major_fault` | ebpf-sensor 探针 | 已落地 |
| cgroup memory 事件 | `memory.events`（low/high/max/oom_kill）+ vmstat 全集 | 独立 kernel-monitor 插件（[manage-agent#70](https://github.com/TuxBuddy/manage-agent/issues/70)，已关 ff46bb5；根 cgroup 6 事件 + vmstat 白名单 25 字段，逐容器归属待 #69 归属引擎接入） | 已落地（host 级；逐容器归属未接） |
| PSI（内存失速） | `psi.memory` | 同上 | 未落地 |

### 2.3 IO 延迟（盘不忙但 Pod IO 慢）

| 层 | 信号 | 来源 | 状态 |
| --- | --- | --- | --- |
| 完成段延迟 | `blockio.latency`（单段直方图 + 慢 IO 事件） | ebpf-sensor blockio 探针（配对正确性 manage-agent#46） | 已落地 |
| 三段定位 | `blockio.q2g` / `blockio.q2d` / `blockio.d2c` + `blockio.io_size` 大小分布 | 契约 kind 已定（system-monitor df3fda3）；探针实现 [manage-agent#71](https://github.com/TuxBuddy/manage-agent/issues/71) 已关（333c871：bio_queue/getrq 补挂四时间戳、降级矩阵如实不伪造段） | 已落地 |
| 容器归属 | 跨 blkcg 合并请求按容器近似归属 | Evidence Contract 标注近似语义 | 归属已接入，近似语义文档化 |

### 2.4 网络重传 / 丢包

| 层 | 信号 | 来源 | 状态 |
| --- | --- | --- | --- |
| 重传事件 | `net.tcp_retrans`（容器归属） | ebpf-sensor tcp 探针 | 已落地 |
| 丢包事件 | `net.skb_drop` | ebpf-sensor reclaim_skbdrop 探针 | 已落地 |
| 容器级网络归因 | 逐容器网络指标与归因 | system-monitor 容器级网络指标（#81）+ manage-agent os-monitor netns 维度（#69） | 已落地 |

## 3. 下钻工作流（判据读法）

1. Pod 异常（慢/OOMKilled/超时）→ 经控制面按 Pod UID 检索该容器归属的信号序列（控制面 `/metrics/series` 与事件管道均带容器标签）；
2. 命中 §2 对应信号即下钻到内核资源瓶颈：限流 → `cpu.throttling` 计数与 `sched.runqlat` 尾延迟同涨；内存压力 → `direct_reclaim`/`major_fault` 上升或 `memory.oom`；IO → `blockio.latency` 分位劣化（三段落地后定位到排队/下发/完成段）；网络 → `tcp_retrans`/`skb_drop` 与容器归因；
3. 全部证据带 `quality` 标注（[Evidence Contract](./specs/evidence-contract.md)），不诚实降级不判真。

## 4. 端到端演示记录（验收①收口条件）

**验收①已达成（2026-12-15 勾选）**：真实 K8s 节点（kind `epic-drill`，containerd CRI，
节点内核 7.0.14-linuxkit）上完成一次完整下钻，演示记录（环境拓扑 / 注入方式 /
UTC 时间线 / 逐环证据 / 结论 / 诚实缺口）见
**[demos/2026-12-15-pod-to-kernel-drilldown.md](./demos/2026-12-15-pod-to-kernel-drilldown.md)**。

判据核对：

- **身份链四环**：k8sreport 只读采集（container.instance 10 行 + k8s.node `api_status=ok`）
  → CRI/CSS 富化（`cri.status pid_source=bpf-cgroup-id`）→ 容器维度指标
  （`container_cpu_throttled` 标签含目标 container_id）→ resource_id 贯通
  （资源行可按 id 解析，事件 `labels.container_id` ↔ 资源 id 后缀逐字一致）；
- **内核瓶颈信号**：四类命中**限流**类——`cpu.throttling` 事件 98 条
  （85–94%，`quality=valid`）+ Pod cgroup 直读 `nr_throttled/nr_periods=90.6%`
  + 业务 wall ≈9.4× CPU 目标而节点 CPU ≈4%；
- **同一次演示同时收口 [TuxBuddy#15](https://github.com/TuxBuddy/TuxBuddy/issues/15) 验收①**：
  Off-CPU（诊断任务 `sched_offcpu`，Top-16 命中该 Pod，interruptible 栈 +
  `unload_confirmed=true`）+ Throttling 联合定位根因候选（cgroup 配额过低）。

演示后仍存的缺口（不阻塞本验收，如实跟踪）：常驻 ebpf-sensor 事件流 → 控制面
未接线（本次 Off-CPU 走诊断任务路径）；`psi.*` 未落地；内存/IO/网络三类信号
本次未注入实测（判据只需四类其一）。
