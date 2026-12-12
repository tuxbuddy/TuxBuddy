# TuxBuddy 路线图（ROADMAP）

> 状态：骨架 · 详细内容按 tuxbuddy/TuxBuddy#4 落地（12 个月演进路线 + 1.0 发布门槛）

## 总览（2026.12 – 2027.11）

| 阶段 | 窗口 | 主题 | 追踪 |
| --- | --- | --- | --- |
| v0.2 架构收敛 | 4–6 周 | 安全基线、统一协议、重复 AI 实现收敛、文档一致性、跨仓交付 | 待开 issue |
| v0.3 分布式基础设施管理 | 8–10 周 | 分布式任务租约、Agent Outbox、状态外置、多副本控制面、统一资源模型 | 待开 issue |
| v0.5 AI Native 运维 | 8–12 周 | goagent-runtime 收敛、专业 Agent、诊断证据、审批策略、MCP Tool Registry | 待开 issue |
| v0.8 多集群与观测生态 | 8–12 周 | K8s / Prometheus / OpenTelemetry / Alertmanager 接入、区域 Agent | 待开 issue |
| v1.0 生产可用版本 | — | 按 1.0 发布门槛验收（可度量） | 待开 issue |

## 说明

- 阶段推进以 issue 关闭为准，本文件只引用 issue，不复制内容；每个阶段的范围/依赖/验收目标/关联 issue 将在 ROADMAP 完整版中给出。
- 排期是规划目标，依赖测试环境与投入，不作为对外承诺。
- 来源：组织级评审结论（2026-12）+ 各仓 open issue backlog（tuxbuddy/TuxBuddy#4）。
