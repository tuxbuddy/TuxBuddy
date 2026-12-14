# Evidence Contract（统一证据表达规范）

- 契约版本：v0（草案；其中证据结构 v0 已在 system-monitor 实现）
- 状态：结构已实现（system-monitor#39），直方图/内核事件/补发语义为草案，待评审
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

证据 `kind` 命名 `<domain>.<name>`；首批（对齐现状与规划）：`cpu.throttling`、`cpu.runqlat`、`memory.oom`、`blockio.latency`、`net.tcp_retrans`、`process.exit`；硬件健康扩展（实现仓 manage-agent 提出，2026-12-14，Epic#13 / manage-agent#57–#59）：`blockio.error`（块 I/O 错误与坏盘预警）、`disk.smart`（磁盘 SMART 劣化计数）、`memory.edac`（EDAC 内存纠错计数）。新增 kind 由实现仓提出、组织级评审登记（同 Resource Contract 扩展规则）。

## 5. 兼容策略

- 证据结构 v0 字段只增不删；`quality` 枚举新增值走 RFC。
- 旧遥测路径（关系库 `{metric, value, tags, ts}`）保留；新证据类型（直方图/事件）接入时按本规范分型，未知类型明确拒绝，不做猜测性解析（manage-service#8 §1）。

## 6. 实现追踪（双向）

| 仓库/issue | 内容 | 状态 |
| --- | --- | --- |
| [system-monitor#39](https://github.com/TuxBuddy/system-monitor/issues/39) | 诊断输出结构化 Evidence（§2 结构 + schema 校验 + quality + resource_id） | **已实现**（已关闭） |
| [system-monitor#43](https://github.com/TuxBuddy/system-monitor/issues/43) | 与 manage-agent eBPF Sensor 共享探针产物与证据契约 | 已关闭（对齐本规范） |
| [manage-service#8](https://github.com/TuxBuddy/manage-service/issues/8) | 直方图/内核事件摄取：observed_at/ingested_at 拆分、event_id 幂等、quality 透传 | 规划中（P0） |
| [manage-agent#8](https://github.com/TuxBuddy/manage-agent/issues/8) | 插件遥测管道分级（指标/事件/制品丢弃策略）、批量长连接上报 | 规划中（P0） |
| [ai-service#5](https://github.com/TuxBuddy/ai-service/issues/5) | 基于内核证据的诊断编排（消费本契约） | 规划中 |
| [manage-frontend#5](https://github.com/TuxBuddy/manage-frontend/issues/5) | 内核可观测看板（消费直方图/事件） | 规划中 |

## 7. 开放问题

- 直方图存储模型（ClickHouse 表/物化视图）与查询 API 形态；
- 证据链（多证据组成一条归因链）是否升为契约对象（当前为 AI 侧约定）；
- 跨仓 evidence_id 生成与唯一性（建议：采集方生成 + source 前缀区分）。
