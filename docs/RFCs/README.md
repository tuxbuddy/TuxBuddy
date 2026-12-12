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

（暂无；第一份 RFC 建议从 manage-service#5 Legacy Adapter 收敛方案或 manage-service#8 遥测分级契约起笔）

## 流程

1. 复制 [template.md](./template.md)，命名 `RFC-NNNN-短标题.md`。
2. 组织级 issue 关联评审，评审通过后更新本目录表。
