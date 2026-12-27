# 架构决策记录（ADRs）

ADR 记录**已经做出**的架构/治理决策及其上下文，供后来者理解"为什么是现在这个样子"。

## 约定

- 文件名：`ADR-NNNN-短标题.md`（如 `ADR-0001-uniform-license.md`），NNNN 从 0001 递增。
- ADR 是不可变历史：只增不改；推翻既有决策时新增 ADR 并把旧 ADR 状态改为 `Superseded by ADR-XXXX`。
- 状态机：`Proposed → Accepted / Rejected`；`Accepted` 可被后续 ADR `Superseded`。

## 目录

| 编号 | 标题 | 状态 |
| --- | --- | --- |
| [ADR-0001](./ADR-0001-uniform-license.md) | 组织默认许可证采用 Apache-2.0（例外逐仓确认） | Accepted |
| [ADR-0002](./ADR-0002-unified-system-telemetry-storage.md) | 系统遥测存储采用「关系库 + ClickHouse 双写分层」与「先合桶再算分位」的唯一口径 | Accepted |
| [ADR-0003](./ADR-0003-product-scope.md) | KuBuddy 独立交付，Manage 保持集群只读观测 | Accepted |

## 流程

1. 复制 [template.md](./template.md)，按编号命名。
2. 在组织级评审（L3）中过审；结论写进"决策"与"后果"小节。
3. 合并后同步更新本 README 的目录表。
