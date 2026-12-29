# 提案（RFCs）

RFC（Request for Comments）用于在**实现之前**讨论跨仓的接口、语义与流程变更。已经做出的决策请走 [ADRs](../ADRs/README.md)。

## 什么时候需要 RFC

- 修改四套统一契约（Resource / Task / Evidence / Capability）的字段或语义；
- 任何破坏性协议变更（见 [COMPATIBILITY.md](../COMPATIBILITY.md) §5）；
- 新增平面组件或新仓库（ARCHITECTURE.md §6 门槛）；
- 影响两个及以上仓库的行为变更。

## 生命周期

`Draft → Review → Accepted / Rejected → Implemented`

- Draft：按模板成文，挂组织级 issue 征集意见；
- Review：组织级评审（L2/L3），意见记录在 issue；
- Accepted：指定落地仓库与实现 issue；契约类变更同步更新 `docs/specs/`；
- Implemented：实现 issue 全部关闭后标记，可沉淀为 ADR（如有长期影响）。

## 目录

| 编号 | 标题 | 状态 | 关联 |
| --- | --- | --- | --- |
| [RFC-0001](./RFC-0001-unified-telemetry-storage.md) | 统一遥测存储的跨仓契约（分层、分位口径、时间语义、幂等与进程级 Top-K） | **Implemented**（补记） | [ADR-0002](../ADRs/ADR-0002-unified-system-telemetry-storage.md)、[TuxBuddy#12](https://github.com/tuxbuddy/TuxBuddy/issues/12)、[TuxBuddy#27](https://github.com/tuxbuddy/TuxBuddy/issues/27) |
| [RFC-0002](./RFC-0002-manage-ark.md) | 在 Manage 查看资产归属与变更 | **Review** | [TuxBuddy#38](https://github.com/tuxbuddy/TuxBuddy/issues/38) · 单部门试运行 · [Ark 实施基线](../specs/2026-12-19-cmdb-ark-design.md) · [资源契约](../specs/resource-contract.md) |
| [RFC-0003](./RFC-0003-product-repositories-console.md) | 产品入口、仓库分工与控制台导航 | **Review** | [仓库地图](../GOVERNANCE.md) · [RFC-0002](./RFC-0002-manage-ark.md) · [控制台导航](https://github.com/tuxbuddy/manage-frontend/blob/a20a683/src/manage/nav.ts) |
| [RFC-0004](./RFC-0004-workload-host-evidence.md) | KuBuddy 工作负载与 Manage 主机证据的只读关联 | **Review** | [TuxBuddy#47](https://github.com/tuxbuddy/TuxBuddy/issues/47) · 暂缓试点 · [字段和授权复验](https://github.com/tuxbuddy/kubuddy-service/issues/150) |
| [RFC-0005](./RFC-0005-user-identity.md) | 通用用户身份与各产品的授权边界 | **Review** | [年度规划 #36](https://github.com/tuxbuddy/TuxBuddy/issues/36) · [联动 #47](https://github.com/tuxbuddy/TuxBuddy/issues/47) · [36 个对照样例](./examples/user-identity-v1.json) |
| [RFC-0006](./RFC-0006-alert-advice.md) | 单条告警的只读建议、人工判断与复测 | **Review** | [TuxBuddy#37](https://github.com/tuxbuddy/TuxBuddy/issues/37) · [AI 样例](https://github.com/tuxbuddy/ai-service/issues/50) · 暂缓试点 |

> **补记说明**：RFC-0001 按 GOVERNANCE §3「影响两个及以上仓库的行为变更先提 RFC」补记**已实施**的契约变更——该契约在实施时未走 RFC 流程，由 2026-12-14 的 L3 评审（[TuxBuddy#27](https://github.com/tuxbuddy/TuxBuddy/issues/27) 流程项）识别为缺口后补齐，故状态直接为 Implemented 并在正文中标注补记，不伪造 Draft → Review 的历史。

## 流程

1. 复制 [template.md](./template.md)，命名 `RFC-NNNN-短标题.md`。
2. 组织级 issue 关联评审，评审通过后更新本目录表。
