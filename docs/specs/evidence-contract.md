# Evidence Contract（统一证据表达规范）

- 契约版本：v0（草案；其中证据结构 v0 已在 system-monitor 实现）
- 状态：结构已实现（system-monitor#39），kind 登记已与实现对齐（容器族见 §4.2.1），直方图/内核事件/补发语义为草案，待评审
- 来源：组织级评审四套契约（tuxbuddy/TuxBuddy#3）· 实现追踪：[system-monitor#39](https://github.com/TuxBuddy/system-monitor/issues/39)（已实现）、[manage-service#8](https://github.com/TuxBuddy/manage-service/issues/8)、[ai-service#5](https://github.com/TuxBuddy/ai-service/issues/5)
- 规范只定义接口与语义，不规定实现方式。

## 1. 范围

统一**诊断证据、指标、日志、探针结果**的表达结构，使下游（AI 分析、控制台看板）能以同一结构消费，并保证结论可追溯。

现状问题：同类证据在不同采集路径下字段命名/单位/时间窗不一致；缺质量标记，AI 易把"不支持"当成"正常"；证据与资源身份未绑定。

## 2. 证据对象（v0，已在 system-monitor 落地）

```json
{
  "evidence_id": "ev_001",
  "resource_id": "res_001",
  "source": "system-monitor",
  "kind": "cpu.throttling",
  "observed_at": "2026-12-12T00:00:00Z",
  "value": 35.2,
  "unit": "percent",
  "window": "5m",
  "quality": "valid",
  "reason": "",
  "artifact_ref": "artifact_001"
}
```

## 3. 关键语义约束

1. **质量标记强制**：`quality ∈ {valid, stale, unsupported, error}`，非 `valid` 必须携带 `reason`。"不支持/过期/采集失败"不得伪装为正常值——这与 system-monitor 既有"不伪造能力"不变量一致，也是组织级不变量（ARCHITECTURE.md §4.4）。
2. **可追溯**：AI 的诊断结论必须能追溯到具体 `evidence_id`；证据链用于归因与审计。
3. **资源绑定**：证据挂 `resource_id`（[resource-contract.md](./resource-contract.md)），多主机场景不串味。
4. **时间语义拆分**（补发场景，来源 manage-service#8 §2）：
   - `observed_at`：事件在内核/节点发生的时间，**断链补发时保持不变**；
   - `ingested_at`：服务端入库时间，服务端负责生成；
   - 未来偏差（future skew）校验只约束未来时间；历史补发按独立保留窗口接收。
5. **事件类证据**：低频高价值内核事件（OOM Kill、进程异常退出、TCP Reset、慢 IO）以独立事件表达，带 `event_id` 幂等去重，agent 重试不产生重复告警（manage-service#8 §3）。
6. **直方图类证据**：延迟分布（run queue、Block IO、TCP RTT）不是单值 gauge，必须表达桶边界/桶计数/sum/count/min/max，支持按时间窗与标签查询分位数（manage-service#8 §3）。
7. **制品引用**：大证据（火焰图/profile）不内联，以 `artifact_ref`（+ sha256 + TTL）引用（与 [task-contract.md](./task-contract.md) §3.6 一致）。

## 4. kind 登记

证据 `kind` 命名 `<domain>.<name>`。新增 kind 由实现仓提出、组织级评审登记（同 Resource Contract 扩展规则）。

登记分两类：**事件类**（共享 `bpf-event/v1` 线格式，机器可读真相源在实现仓）**度量类**（采集仓直接产出的 EvidenceRecord）。两类都遵守 §3.1：拿不到一律 `unsupported` + `reason`，不返回 0 或占位值。

### 4.1 事件类 kind（共享 `bpf-event/v1`）

事件类 kind 的**唯一真相源是实现仓的共享 schema**，契约不重复枚举、避免两处漂移：

- system-monitor：`crates/monitor-core/src/probeschema.rs` 的 `EVENT_KINDS`，机器可读副本 `docs/superpowers/specs/2026-12-12-bpf-event-schema.json` 的 `kind` 枚举；
- manage-agent：`internal/bpfevent/bpfevent.go` 的 `EventKinds`；
- 两侧共用黄金向量 `2026-12-12-bpf-event-vectors.json`，manage-agent 由 `scripts/sync-bpf-event-vectors.sh` 同步并在 CI 校验漂移。

已登记的事件类 kind：`sched.runqlat`、`blockio.latency`、`blockio.error`、`net.tcp_retrans`、`memory.oom`、`vfs.read`、`vfs.write`、`vfs.open`、`vfs.fsync`、`memory.major_fault`、`memory.direct_reclaim`、`net.skb_drop`、`irq.hardirq`、`irq.softirq`、`sched.wakeup_latency`、`sched.migrations`、`disk.smart`、`memory.edac`、`cpu.throttling`。

> 登记以实现为准：本次登记同时更正了此前首批清单里的两个陈旧名——`cpu.runqlat` 的实现名为 `sched.runqlat`；`process.exit`（进程异常退出，见 §3.5 事件类语义）**尚无实现产出**，按 §4.2 的登记纪律暂不登记，待实现仓落地后再补。

### 4.2 度量类 kind

度量类 kind 由采集仓产出，登记以**与实现产出一一对应**为准：某个 kind 只有在实现仓确实产出该 EvidenceRecord 时才登记，避免契约先于实现——实现未落地却已登记，等于对外承诺了尚不存在的能力。

#### 4.2.1 容器观测类 `container.*`

实现：system-monitor `crates/monitor-linux/src/container.rs`（`ContainerInfo::evidence()`，经 MCP `container_list` 暴露）。

| kind | 语义 | 单位 | 窗口 |
| --- | --- | --- | --- |
| `container.identity.runtime` | 容器运行时（docker / containerd / crio / podman） | text | instant |
| `container.identity.id` | 容器 id | text | instant |
| `container.identity.name` | 容器名 | text | instant |
| `container.identity.pod_uid` | Kubernetes Pod UID | text | instant |
| `container.identity.pod_qos` | Kubernetes Pod QoS | text | instant |
| `container.pids` | 容器内进程数 | count | instant |
| `container.cpu.usage` | 累计 CPU 时间 | microseconds | cumulative |
| `container.memory.usage` | 当前内存占用 | bytes | instant |
| `container.io.read_bytes` | 累计读字节 | bytes | cumulative |
| `container.io.write_bytes` | 累计写字节 | bytes | cumulative |
| `container.limits.cpu` | CPU 配额原文（`max` 或 `quota period`） | text | instant |
| `container.limits.memory` | 内存上限原文 | text | instant |
| `container.limits.pids` | 进程数上限原文 | text | instant |
| `container.start_time` | 容器启动时间（RFC3339 UTC） | text | instant |
| `container.image` | 镜像名 | text | instant |
| `container.namespace` | 命名空间维度整体不可读时的兜底条目 | text | instant |

参数化 kind：`container.namespace.<ns_type>`，值形如 `4026531837:isolated`（inode 与是否与宿主共享）。`<ns_type>` 取值以实现为准：Linux 命名空间维度（`mnt`、`pid`、`net`、`uts`、`ipc`、`cgroup`、`user`）。

**读不到 ≠ 不存在**：以上每一项在采集不到时产出 `quality=unsupported` + `reason`（说明缺什么、需何种权限），**不**返回 0、也不省略该条。命名空间维度读不到时产出 `container.namespace` 兜底条目并说明原因，避免被读成「容器没有命名空间」。镜像、容器名、K8s namespace 需运行时元数据（docker inspect / CRI），cgroupfs 路径不可得。

**与 Resource Contract 的关联字段**（详见 [resource-contract.md](./resource-contract.md)）：

| 关联字段 | 证据侧载体 | 说明 |
| --- | --- | --- |
| `container_id` | `container.identity.id` | 容器实例标识，对应 Resource Contract 的 `container.instance` |
| `pod_uid` | `container.identity.pod_uid` | Pod 标识，对应 `k8s.pod` |
| `namespace` | `container.namespace.<ns_type>` | Linux 命名空间维度（mnt/pid/net/…），**不是** K8s namespace |
| `resource_id` | 证据 `resource_id` 字段 | 容器级派生口径 `res_<runtime>_<id 前 12 位或名字>`（如 `res_docker_3d07bc472149`）；控制面 Resource Contract 落地后由控制面下发规范 ID |

> K8s namespace 与容器名的来源是运行时元数据（docker inspect / CRI），由 manage-agent 侧 CRI 解析器补齐（manage-agent#15），**不属于** `container.*` kind 族；契约不登记实现未产出的 kind。

#### 4.2.2 主机能力与探针类 `capability.*` / `probe.*`

实现：system-monitor `crates/monitor-linux/src/caps.rs`、`crates/monitor-linux/src/ebpf.rs`、MCP 工具面。

| kind | 语义 | 单位 | 窗口 |
| --- | --- | --- | --- |
| `capability.<name>` | 单项主机能力探测结论（如 `capability.psi`、`capability.btf`） | text | instant |
| `capability.ebpf.<feature>` | 单项 eBPF 特性位探测结论（如 `capability.ebpf.btf_core`、`capability.ebpf.ringbuf`） | text | instant |
| `capability.probe_helper` | root 探针辅助服务就绪状态 | text | instant |
| `probe.functions` / `probe.syscalls` / `probe.uprobe_targets` | 探针面已加载的函数 / 系统调用 / uprobe 目标数 | count | instant |
| `probe.hits` | 探针轮询命中的调用总数（`probe_poll`） | count | instant |

能力探测按**特性位**逐项给结论：不可用即 `unsupported` + 探测依据，不整体放行也不整体拒绝。

#### 4.2.3 诊断会话类

实现：system-monitor `crates/monitor-app/src/diagnose.rs` 与 MCP `diag_add_evidence`。

| kind | 语义 | 单位 | 窗口 | 产出方 |
| --- | --- | --- | --- | --- |
| `misc.fact` | 未分类事实（降级路径，value = 事实文本） | 未设置 | 未设置 | 实现产出（`diagnose.rs::add_evidence`） |
| `legacy.fact` | 早于证据契约的会话记录降级标记（`quality=stale` + 原因） | 沿用原记录 | 沿用原记录 | 实现产出（会话加载降级） |
| `psi.cpu.some` | PSI 压力 some 平均值（CPU 维度） | percent | instant | 调用方声明（`diag_add_evidence`） |
| `cpu.utilization` | CPU 利用率 | percent | instant | 调用方声明（`diag_add_evidence`；工具描述把它与 `psi.cpu.some` 并列为推荐 kind） |

`cpu.throttling` 已作为事件类 kind 登记于 §4.1，此处不重复登记。

`diag_add_evidence` 的 `kind` 由调用方给出：调用方须声明一个**已登记**的 kind，并自带与该 kind 一致的 `unit`/`window`，否则下游无法按单位聚合。实现侧**不校验 kind 是否已登记**——`diag_add_evidence` 只对未传 kind 的场景兜底为 `misc.fact`，结构校验只管字段完备与 `quality`/`reason` 匹配，不做 kind 白名单，也不猜测未登记 kind 的语义。因此「须用已登记 kind」是**调用方义务**，由调用方与本规范对齐；未登记的 kind 对下游等同于未定义语义。

## 5. 兼容策略

- 证据结构 v0 字段只增不删；`quality` 枚举新增值走 RFC。
- 旧遥测路径（关系库 `{metric, value, tags, ts}`）保留；新证据类型（直方图/事件）接入时按本规范分型，未知类型明确拒绝，不做猜测性解析（manage-service#8 §1）。

## 6. 实现追踪（双向）

| 仓库/issue | 内容 | 状态 |
| --- | --- | --- |
| [system-monitor#39](https://github.com/TuxBuddy/system-monitor/issues/39) | 诊断输出结构化 Evidence（§2 结构 + schema 校验 + quality + resource_id） | **已实现**（已关闭） |
| [system-monitor#42](https://github.com/TuxBuddy/system-monitor/issues/42) | 容器与 Pod 关联观测：cgroupfs 采集 + `container.*` 证据族（§4.2.1） | **已落地**（已关闭） |
| [system-monitor#43](https://github.com/TuxBuddy/system-monitor/issues/43) | 与 manage-agent eBPF Sensor 共享探针产物与证据契约 | 已关闭（对齐本规范） |
| [manage-agent#15](https://github.com/TuxBuddy/manage-agent/issues/15) | 容器/Pod 元数据关联：CRI 解析产出 container_id / pod_uid / K8s namespace（§4.2.1 关联字段的运行时侧来源） | **已落地**（已关闭） |
| [manage-service#8](https://github.com/TuxBuddy/manage-service/issues/8) | 直方图/内核事件摄取：observed_at/ingested_at 拆分、event_id 幂等、quality 透传 | **已落地**（已关闭） |
| [manage-agent#8](https://github.com/TuxBuddy/manage-agent/issues/8) | 插件遥测管道分级（指标/事件/制品丢弃策略）、批量长连接上报 | **已落地**（已关闭） |
| [ai-service#5](https://github.com/TuxBuddy/ai-service/issues/5) | 基于内核证据的诊断编排（消费本契约） | **已落地**（已关闭） |
| [manage-frontend#5](https://github.com/TuxBuddy/manage-frontend/issues/5) | 内核可观测看板（消费直方图/事件） | **已落地**（已关闭） |

## 7. 开放问题

- 直方图存储模型（ClickHouse 表/物化视图）与查询 API 形态；
- 证据链（多证据组成一条归因链）是否升为契约对象（当前为 AI 侧约定）；
- 跨仓 evidence_id 生成与唯一性（建议：采集方生成 + source 前缀区分）。
