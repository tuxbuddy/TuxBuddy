# TuxBuddy 路线图（ROADMAP）：2026.12 – 2027.11

> 状态：生效中 · 来源：组织级评审结论（tuxbuddy/TuxBuddy#4）+ 各仓 open issue backlog（2026-12-13 盘点）
>
> **排期声明**：以下窗口是规划目标，依赖测试环境与人力投入，不作为对外承诺。阶段推进以 issue 关闭为准，本文只引用 issue，不复制内容。

## 总览

| 阶段 | 窗口 | 主题 | 主线 |
| --- | --- | --- | --- |
| [v0.2](#v02-架构收敛) | 4–6 周 | 架构收敛 | 安全基线 · 统一协议与契约 · 重复 AI 实现收敛 · 跨仓交付 |
| [v0.3](#v03-分布式基础设施管理) | 8–10 周 | 分布式基础设施管理 | 任务租约 · Outbox · 状态外置 · 多副本控制面 · 统一资源模型 |
| [v0.5](#v05-ai-native-运维) | 8–12 周 | AI Native 运维 | goagent-runtime 收敛 · 专业 Agent · 诊断证据 · 审批策略 · L1→L2 闭环 |
| [v0.8](#v08-多集群与观测生态) | 8–12 周 | 多集群与观测生态 | K8s · Prometheus/OTel/DeepFlow · 区域 Agent · eBPF 探针矩阵 |
| [v1.0](#v10-生产可用版本与发布门槛) | — | 生产可用 | 按 §6 发布门槛逐条验收 |

## v0.2 架构收敛

**目标**：先收敛再扩展。安全 P0 缺口补齐、协议/契约统一、两套重复 AI 实现归一、跨仓交付有了统一清单。

| 方向 | 内容 | 跟踪 issue |
| --- | --- | --- |
| 安全基线 | 一次性注册令牌收紧、节点本地策略与拒绝权、升级包签名回滚、特权执行隔离、沙箱 fail closed、confirm_store 修复、前端 HttpOnly 会话 | [manage-service#2](https://github.com/TuxBuddy/manage-service/issues/2)、[manage-agent#29](https://github.com/TuxBuddy/manage-agent/issues/29)、[manage-agent#4](https://github.com/TuxBuddy/manage-agent/issues/4)、[manage-agent#5](https://github.com/TuxBuddy/manage-agent/issues/5)、[ai-agent#2](https://github.com/TuxBuddy/ai-agent/issues/2)、[ai-service#2](https://github.com/TuxBuddy/ai-service/issues/2)、[manage-frontend#3](https://github.com/TuxBuddy/manage-frontend/issues/3) |
| 统一协议 | 旧 TCP/tRPC/HTTP 收敛到 Legacy Adapter；遥测类型化载荷与 data_type 白名单；插件遥测管道分级 | [manage-service#5](https://github.com/TuxBuddy/manage-service/issues/5)、[manage-service#8](https://github.com/TuxBuddy/manage-service/issues/8)、[manage-agent#8](https://github.com/TuxBuddy/manage-agent/issues/8) |
| 契约与治理 | 四套契约 v0 评审定稿；许可证整改落地；组织文档与各仓 README 对齐 | [TuxBuddy#3](https://github.com/TuxBuddy/TuxBuddy/issues/3)、[TuxBuddy#2](https://github.com/TuxBuddy/TuxBuddy/issues/2)、[TuxBuddy#1](https://github.com/TuxBuddy/TuxBuddy/issues/1)、[manage-frontend#4](https://github.com/TuxBuddy/manage-frontend/issues/4)、[manage-agent#26](https://github.com/TuxBuddy/manage-agent/issues/26) |
| AI 收敛 | 控制面移除自建聊天引擎，AI 会话收敛到 ai-service；Agent Harness 收敛到 goagent-kernel/runtime | [manage-service#4](https://github.com/TuxBuddy/manage-service/issues/4)、[ai-service#3](https://github.com/TuxBuddy/ai-service/issues/3)、[ai-agent#1](https://github.com/TuxBuddy/ai-agent/issues/1) |
| 跨仓交付 | 统一发行清单 release.yaml 与跨仓兼容矩阵 | [manage#1](https://github.com/TuxBuddy/manage/issues/1) |

**验收目标**：release 模式默认仅一次性令牌注册；节点可拒绝越权动作（`DENIED_BY_LOCAL_POLICY`）；四套契约 v0 经评审并有实现仓认领；manage-service 内不再存在自建通用 AI 引擎；release.yaml 能表达一次跨仓组合发布。

## v0.3 分布式基础设施管理

**目标**：控制面从单实例语义走向可水平扩展：租约替代进程内锁，节点结果可靠落盘，状态外置，副本可扩。

| 方向 | 内容 | 跟踪 issue |
| --- | --- | --- |
| 分布式任务租约 | 仓库同步/发布/迁移改数据库租约 + Fencing Token，替代进程内 KeyedMutex | [manage-service#1](https://github.com/TuxBuddy/manage-service/issues/1) |
| Agent Outbox | 命令结果本地持久化、断线补发、按 task/attempt/fencing 幂等去重 | [manage-agent#3](https://github.com/TuxBuddy/manage-agent/issues/3) |
| 状态外置 | Agent Session/Run 执行域外置共享存储，活跃轮次与 deadline 锚点可恢复 | [ai-service#1](https://github.com/TuxBuddy/ai-service/issues/1) |
| 多副本控制面 | HA 部署模式：副本数、滚动升级与状态外置联动 | [manage#2](https://github.com/TuxBuddy/manage/issues/2) |
| 统一资源模型 | Resource Contract 落地：稳定 resource_id 替代 IP 主标识 | [manage-service#6](https://github.com/TuxBuddy/manage-service/issues/6) |
| 可靠性验证 | 安装/升级/备份/恢复全链路 E2E | [manage#6](https://github.com/TuxBuddy/manage/issues/6) |

**验收目标**：控制面 3 副本下任务不丢不重（副本切换后 fencing 生效）；节点断链 30 分钟补发后任务状态与时间线正确；`linux.host` 与 `k8s.node` 两类资源以 resource_id 贯通任务与证据。

## v0.5 AI Native 运维

**目标**：把"人看图表"升级为"异常触发取证、AI 归因、审批执行"。这是智能运维闭环（[closed-loop.md](./closed-loop.md)）的核心阶段。

| 方向 | 内容 | 跟踪 issue |
| --- | --- | --- |
| 运行时收敛 | ai-service / ai-agent 统一到 goagent-kernel / goagent-runtime（延续 v0.2 未竟项） | [ai-service#3](https://github.com/TuxBuddy/ai-service/issues/3)、[ai-agent#1](https://github.com/TuxBuddy/ai-agent/issues/1) |
| 专业 Agent | Agent Profile / Skills / Toolset / Policy 配置化定义 | [ai-service#4](https://github.com/TuxBuddy/ai-service/issues/4) |
| 远程诊断 | 诊断任务下发/取消/证据回传 API；按需深度探针（On-CPU/Off-CPU 限时自动卸载） | [manage-service#9](https://github.com/TuxBuddy/manage-service/issues/9)、[manage-agent#16](https://github.com/TuxBuddy/manage-agent/issues/16) |
| 证据驱动诊断 | ai-service 消费 Evidence Contract 的诊断编排与探针工具 | [ai-service#5](https://github.com/TuxBuddy/ai-service/issues/5) |
| L1→L2 闭环 | 内核异常告警规则自动触发限时诊断（冷却、并发上限、节点策略优先） | [manage-service#10](https://github.com/TuxBuddy/manage-service/issues/10) |
| 常驻事件探针 | OOM Kill / 进程生命周期 / TCP / 块设备 IO 探针 | [manage-agent#13](https://github.com/TuxBuddy/manage-agent/issues/13)、[manage-agent#10](https://github.com/TuxBuddy/manage-agent/issues/10)、[manage-agent#11](https://github.com/TuxBuddy/manage-agent/issues/11)、[manage-agent#12](https://github.com/TuxBuddy/manage-agent/issues/12) |
| 能力与审批 | 插件 SDK 版本化与能力协商（Capability Contract 落地） | [manage-agent#6](https://github.com/TuxBuddy/manage-agent/issues/6) |
| 前端工作台 | 页面从 CRUD 转向运维任务与事件工作台 | [manage-frontend#6](https://github.com/TuxBuddy/manage-frontend/issues/6) |

**验收目标**：注入 OOM / run queue P99 异常后，规则在评估周期内自动创建带 TTL 的诊断任务，证据与制品回传 ai-service 并产出可追溯 evidence_id 的归因；冷却与并发抑制生效；审批凭证与执行参数绑定。

## v0.8 多集群与观测生态

**目标**：从主机管控扩展到多集群与生态观测数据接入，eBPF 探针矩阵铺满，兼容性有真实测试矩阵背书。

| 方向 | 内容 | 跟踪 issue |
| --- | --- | --- |
| K8s 与云 Provider | 云平台与 Kubernetes 资源的 Provider 扩展机制 | [manage-service#7](https://github.com/TuxBuddy/manage-service/issues/7) |
| 容器级观测 | Cgroup / CRI / K8s 元数据关联 | [manage-agent#15](https://github.com/TuxBuddy/manage-agent/issues/15) |
| eBPF 探针矩阵 | VFS/页缓存、内存回收/丢包位置、中断/唤醒延迟、探针租约与资源预算、内核能力探测 | [manage-agent#21](https://github.com/TuxBuddy/manage-agent/issues/21)、[manage-agent#22](https://github.com/TuxBuddy/manage-agent/issues/22)、[manage-agent#23](https://github.com/TuxBuddy/manage-agent/issues/23)、[manage-agent#20](https://github.com/TuxBuddy/manage-agent/issues/20)、[manage-agent#14](https://github.com/TuxBuddy/manage-agent/issues/14)、[manage-agent#9](https://github.com/TuxBuddy/manage-agent/issues/9) |
| 观测生态接入 | Prometheus / OpenTelemetry / Alertmanager / DeepFlow 告警与数据接入闭环"发现"阶段（issue 待开） | 待开 issue |
| 区域 Agent | 多区域分层接入（issue 待开） | 待开 issue |
| 内核看板 | 延迟直方图、内核事件时间线与按需诊断入口 | [manage-frontend#5](https://github.com/TuxBuddy/manage-frontend/issues/5) |
| 兼容矩阵 | ARM64/AMD64/国产 Linux 真实环境矩阵；多内核多架构 eBPF 测试与制品校验 | [manage-agent#30](https://github.com/TuxBuddy/manage-agent/issues/30)、[manage#4](https://github.com/TuxBuddy/manage/issues/4) |
| 仓库域解耦 | 软件仓库域抽离独立领域模块与 Worker | [manage-service#11](https://github.com/TuxBuddy/manage-service/issues/11) |
| 交付增强 | 离线安装包、SBOM、制品签名、Helm OCI 标准化；GitOps/Operator 模式 | [manage#3](https://github.com/TuxBuddy/manage/issues/3)、[manage#5](https://github.com/TuxBuddy/manage/issues/5) |

**验收目标**：≥10 个 K8s 集群经 Provider 接入并统一资源视图；Prometheus/Alertmanager 告警可进入闭环"发现"阶段（外部接入契约落地）；eBPF 探针在测试矩阵内核上按 capability 探测自动降级不崩溃。

## v1.0 生产可用版本与发布门槛

**目标**：按下列**发布门禁**逐条验收；任何一条不达标即阻塞 1.0 发布。各仓 CI/发布流程逐步对齐门禁。

| # | 门槛 | 度量方式 | 关联 |
| --- | --- | --- | --- |
| 1 | 1000 节点规模压测 | 1000 节点、60s 心跳 + 常驻指标上报下，控制面 API P99 < 500ms、无消息积压告警；出具压测报告 | 待开 issue |
| 2 | 10 集群集成验证 | ≥10 个真实/仿真集群经 Provider 接入，资源/任务/证据全链路可用 | manage-service#7 |
| 3 | 控制面 3 副本 HA | 故障注入副本切换，进行中任务零丢失、零重复副作用（fencing 审计） | manage#2、manage-service#1 |
| 4 | Agent 资源占用 | 常驻态 RSS ≤ 50 MiB、稳态 CPU ≤ 1%（单核，5 分钟均值），压测报告附曲线 | manage-agent 压测（待开 issue） |
| 5 | 任务可靠性 | 断链/超时/副本切换注入用例下，任务终态收敛正确（Unknown→对账→终态），无僵尸执行（探针/命令残留为零） | manage-service#3、manage-agent#3 |
| 6 | 高危动作全量审计 | 高危能力（capability 审批级）100% 有审批凭证 + 审计记录；抽样回放可还原"谁、何时、对哪台节点、做了什么、结果如何" | manage-agent#6、manage-service#9 |
| 7 | 双架构 | AMD64 + ARM64 构建、测试矩阵绿；国产 Linux 档案纳入 | manage-agent#30、manage#4 |
| 8 | ≥30 类故障用例 | 建立故障用例库（CPU/内存/IO/网络/容器/K8s…），端到端跑通"发现→定位→采集→分析→规划→审批→执行→验证"的比例与清单留档（未打通阶段如实标注） | [closed-loop.md](./closed-loop.md) |
| 9 | 安全专项 | release 硬校验全绿；权限矩阵复核；高危动作越权/重放/参数篡改用例全部被拒并有审计 | [SECURITY.md](./SECURITY.md) §4 全部 P0 关闭 |
| 10 | 容灾 | 备份/恢复 E2E（manage#6）：数据丢失窗口 ≤ 1 个备份周期，RTO 有实测数字 | manage#6 |
| 11 | AI Eval 三项指标 | ① 诊断准确率（标准故障集上的根因命中率，目标值随基线评审定）；② 结论证据可追溯率（结论引用 evidence_id 的比例 = 100%）；③ 高危动作审批覆盖率（= 100%） | ai-service#5、ai-service#4 |

## 维护

- 阶段进入/退出在组织级评审（L3）上决议，本文件同步更新状态；新 backlog issue 归入对应阶段并回填链接。
- 与各仓 README 版本声明的一致性纳入 GOVERNANCE §6 的文档核对。
