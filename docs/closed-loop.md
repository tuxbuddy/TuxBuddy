# 智能运维闭环（CLOSED LOOP）：发现 → 定位 → 采集 → 分析 → 规划 → 审批 → 执行 → 验证 → 沉淀

> 状态：生效中 · 来源：组织级评审（tuxbuddy/TuxBuddy#5）· 组件现状核对：2026-12-15（各仓 main；定位口径对齐 Linux-first 收敛 [TuxBuddy#8](https://github.com/TuxBuddy/TuxBuddy/issues/8)）
>
> **如实声明**：本文标注每阶段的"已具备 / 部分具备 / 规划中 / 外部依赖"。组织不允许"文档声称已闭环但代码未打通"；未打通的阶段如实标注，并在 §4 给出断点跟踪。

> **2026-12-28 核验**　[任务终态、审批与故障样本](plans/2027/phase-c-p0.md#gate-07) 分别有模拟接管、隔离回放及本机模型记录。三类模型样本未在同次真实流程走完八阶段，尚无实战通过率。保留下文原能力核对时间。

## 1. 为什么是闭环

相对于传统主机管控平台（资产 + 命令 + 图表），TuxBuddy 的差异化是**一次故障从发现到沉淀的完整链路**：告警进来，资源定位，证据采集，AI 归因，人审批，节点执行，指标验证，案例沉淀。当前各仓具备闭环的局部能力，端到端链路依赖本文定义与各阶段 issue 追踪。

## 2. 九阶段定义（责任组件与当前状态）

| # | 阶段 | 负责组件 | 输入 → 产出 | 当前状态 |
| --- | --- | --- | --- | --- |
| 1 | 发现 | Prometheus / DeepFlow（外部）；manage-service 告警规则 | 监控数据 → 告警事件 | **已具备（契约已落地，外部依赖部分）**：控制面规则引擎已交付（[manage-service#10](https://github.com/TuxBuddy/manage-service/issues/10) 已关，f88749e：内核异常告警规则 + 自动触发限时诊断 L1→L2 联动）；外部告警入站契约已交付（[TuxBuddy#19](https://github.com/TuxBuddy/TuxBuddy/issues/19) 已关：Alertmanager/Prometheus 入站端点 manage-service#38 + OTel 导出 #39；**如实缺口**：DeepFlow 未覆盖、OTel 导出缺省关闭未做远端联通演练）；system-monitor 桌面侧有本地告警阈值 |
| 2 | 定位资源 | manage-service | 告警事件 → 受影响主机 / Pod（resource_id） | **已具备**：Resource Contract 已交付（[manage-service#6](https://github.com/TuxBuddy/manage-service/issues/6) 已关），稳定 `resource_id` 替代 IP 主标识，资源解析面 `GET /resources/:resource_id` 可用（TuxBuddy#9 演示实测：container.instance / k8s.node 按 id 解析） |
| 3 | 采集 | system-monitor；manage-agent 插件 | resource_id → PSI / cgroup / 调度证据、指标、内核事件 | **已具备（单机）/ 部分具备（节点通道）**：system-monitor 已实现 PSI、cgroup、探针与诊断会话（[system-monitor#39](https://github.com/TuxBuddy/system-monitor/issues/39)）；manage-agent L1 插件指标已通；eBPF Sensor 已落地（调度/块 IO/TCP/OOM/回收/VFS/IRQ 等多探针，#10–#23），深度按需诊断 On-CPU/Off-CPU 已交付（[manage-agent#16](https://github.com/TuxBuddy/manage-agent/issues/16) 已关；TuxBuddy#9/#15 演示实测 `sched_offcpu` 经控制面诊断任务走通并回执 `unload_confirmed=true`）；直方图/事件摄取已实现（[manage-service#8](https://github.com/TuxBuddy/manage-service/issues/8) 已关）。**如实缺口**：常驻 ebpf-sensor 事件流 → 控制面未接线（演示中 Off-CPU 走诊断任务路径） |
| 4 | 分析 | ai-service | 证据链 → 根因假设 + 证据引用 | **已具备**：diaglite/diagagent 多轮 LLM 诊断已实现；证据驱动编排已交付（[ai-service#5](https://github.com/TuxBuddy/ai-service/issues/5) 已关，177c7a7：证据层 Evidence Contract 对齐 + 结论必须引用 evidence_id/artifact_ref 硬规则 + 按需探针工具 5 个走 guardx/invoke 门禁） |
| 5 | 规划 | ai-service | 根因 → 修复计划 + 风险等级 | **局部具备（单机）**：system-monitor 诊断会话含 `diag_submit_plan`；统一的计划结构 / risk_level 标准未定（依赖 [capability-contract](./specs/capability-contract.md)） |
| 6 | 审批 | manage-service（目标）；system-monitor mcp-approve（单机已实现） | 计划 → 授权凭证 | **已具备**：system-monitor 单机一次性审批凭证 + 审计；控制面侧凭证绑定已交付——一次性审批凭证绑定 params 哈希（[manage-service#9](https://github.com/TuxBuddy/manage-service/issues/9) 已关，消费原子占位/重放拒绝/过期拒绝，见 manage-service docs/DIAGNOSIS.md）+ 插件能力协商对齐 Capability Contract（[manage-agent#6](https://github.com/TuxBuddy/manage-agent/issues/6) 已关）+ 节点本地策略拒绝权（[manage-agent#29](https://github.com/TuxBuddy/manage-agent/issues/29) 已关） |
| 7 | 执行 | manage-agent；system-monitor（单机） | 授权凭证 + 参数 → 执行记录 | **已具备**：命令/运维任务通道已实现（默认关闭，需显式开启）；诊断类任务已交付（[manage-service#9](https://github.com/TuxBuddy/manage-service/issues/9) 已关：白名单模板、TTL 到点卸载、取消即卸载、证据/制品回传；TuxBuddy#9 演示实测 `actual_runtime_ms=100031` + `unload_confirmed=true`） |
| 8 | 验证 | system-monitor / Prometheus | 修复前后指标 → 验证结论 | **已具备**：诊断会话含 `diag_verify`（单机）；跨系统"修复前后指标对比"标准任务已交付（[manage-service#31](https://github.com/tuxbuddy/manage-service/issues/31) 已关，b503fb5：verification_tasks 域、基线窗→验证窗→判定、每判定携带 evidence_id） |
| 9 | 沉淀 | ai-service | 执行与验证记录 → 故障案例 / Runbook | **已具备**：机器记忆、技能、知识库检索已实现；结构化沉淀已交付（[ai-service#7](https://github.com/TuxBuddy/ai-service/issues/7) 已关，94e05e5 等四提交：incident_cases 全链六阶段、导出幂等、相似检索注入、自动归档、180 天保留期）；主库同源已补齐（[ai-service#16](https://github.com/TuxBuddy/ai-service/issues/16) 已关，0287e7b：diagagent 案例库按主服务同一 driver/DSN 打开 sqlite/mysql/postgres 三态、共享同库，未配置/打开失败显式 WARN + `cases_status` 健康面/会话可观测，不再静默关闭）；**如实缺口**：runbook 反链单向 |

状态口径：**已具备** = 实现已合入 main 且有验收；**部分/局部具备** = 关键子能力已实现、契约或跨组件链路未通；**规划中** = 只有 issue，无实现；**外部依赖** = 依赖组织外系统。

### 资产归属如何辅助定位

[RFC-0002](./RFCs/RFC-0002-manage-ark.md) 已在单部门试运行。在第 2 步从告警和主机详情查看当前可见的归属及变更。值班人可选「带入 AI 诊断」，提问时附加环境、应用和变更摘要。联系方式和负责人姓名不随附件发送。以 OOM 告警为例，值班人可联系应用负责人，并用同一时间窗的内核事件核对近期变更。变更时间相近本身不足以认定根因。缺少授权、无法匹配或 Ark 离线时继续现有取证流程。告警通知、确认和关闭在 Manage 完成。审批、执行、验证仍由原组件负责。

## 3. 标杆样例：CPU Throttling

以"某容器 CPU 被限流导致业务延迟升高"为标杆场景，逐阶段走一遍（目标态）：

1. **发现**：Prometheus（或 manage-service#10 规则）产生 `cpu.throttling` 告警事件；
2. **定位**：manage-service 经告警携带的 `resource_id` 定位受影响 Pod / 主机（Resource Contract）；
3. **采集**：system-monitor / manage-agent eBPF Sensor 采集 PSI、cgroup 限额、run queue 延迟直方图（Evidence Contract，quality 标记）；
4. **分析**：ai-service 消费证据链，产出根因假设（如 cgroup quota 过低 + runqlat 高），结论引用 evidence_id；
5. **规划**：ai-service 给出修复计划（如"将该 cgroup 配额上调至 2 核"）并标注 risk_level=medium；
6. **审批**：manage-service 校验能力声明（approval_required）与节点本地策略，签发一次性凭证，绑定计划参数；
7. **执行**：manage-agent 校验凭证与本地策略后执行，回执执行记录（fencing 幂等）；
8. **验证**：对比修复前后 throttling / runqlat 指标（system-monitor / Prometheus），产出验证证据；
9. **沉淀**：ai-service 将"现象→证据→计划→执行→验证"整链存为故障案例与 Runbook。

### 当前能跑通到第几阶段（如实声明）

| 链路 | 可跑通范围（2026-12-15） |
| --- | --- |
| **单机链路**（system-monitor 自身 + MCP 客户端） | 九阶段全部：本地阈值告警 → 本机定位 → PSI/cgroup/探针采集（#39 结构化证据）→ LLM 分析（diagagent / 任意 MCP 客户端）→ `diag_submit_plan` → `diag_approve`（一次性凭证）→ `diag_execute` → `diag_verify` → 案例存留本地。**能跑通到"审批"及之后** |
| **跨组件链路**（控制面 → 节点 → AI） | 可达"采集 + 深度诊断 + 人工审批执行"：manage-agent L1 指标与内核事件 → 控制面图表/事件面；**eBPF 深度诊断已打通**——控制面创建 `sched_offcpu` 诊断任务 → 节点挂载探针 → 证据回传 + `unload_confirmed`（TuxBuddy#9 演示实测，见 [demos/2026-12-15-pod-to-kernel-drilldown.md](./demos/2026-12-15-pod-to-kernel-drilldown.md)）；告警规则 + 自动触发限时诊断联动已交付（manage-service#10）。**仍缺**：AI 侧自动联动（发现→定位→自动采集的无人值守链）与常驻探针事件流接线——前者依赖告警→AI 的触发编排，后者见 TuxBuddy#9 演示记录 §7 缺口 2 |

## 4. 断点与跟踪（闭环三大缺口）

| 断点 | 交付情况与后续跟踪 |
| --- | --- |
| ① 告警事件如何进入 | ~~外部系统接入契约；控制面规则引擎与自动诊断联动~~ **已交付**（2026-12-15 核对）：[manage-service#10](https://github.com/TuxBuddy/manage-service/issues/10) 已关（f88749e，告警规则 + L1→L2 自动限时诊断联动）；外部接入 [TuxBuddy#19](https://github.com/TuxBuddy/TuxBuddy/issues/19) 已关（Alertmanager/Prometheus 入站 #38 + OTel 导出 #39）。**残余**：DeepFlow 未覆盖；OTel 导出缺省关闭、未做远端 collector 联通演练 |
| ② 证据如何串成链 | ~~Evidence Contract 全链路；直方图/事件摄取~~ **已交付**（2026-12-15 核对）：[system-monitor#39](https://github.com/TuxBuddy/system-monitor/issues/39)、[manage-service#8](https://github.com/TuxBuddy/manage-service/issues/8) 已关（直方图/内核事件摄取）、[ai-service#5](https://github.com/TuxBuddy/ai-service/issues/5) 已关（177c7a7，evidence_id 贯通采集→分析→结论）。**残余**：常驻 ebpf-sensor 事件流 → 控制面未接线（TuxBuddy#9 演示 §7 缺口 2） |
| ③ 审批凭证如何绑定执行 | ~~审批凭证 ↔ Capability ↔ 参数三方绑定；节点本地策略拒绝权~~ **已交付**（2026-12-15 核对）：[manage-agent#6](https://github.com/TuxBuddy/manage-agent/issues/6)、[manage-agent#29](https://github.com/TuxBuddy/manage-agent/issues/29)、[manage-service#9](https://github.com/TuxBuddy/manage-service/issues/9) 均已关（一次性凭证绑定 params 哈希、原子消费、本地策略 deny） |

配套契约规范见 [specs/](./specs/)（Resource / Task / Evidence / Capability）；阶段推进与里程碑归属见 [ROADMAP.md](./ROADMAP.md)（Linux-first 五阶段：L1→L2 联动提前至 v0.2，证据驱动诊断与工作台在 v0.8，生态接入为并行 P2 Epic）。

## 5. 验收方式

- 每次组织级评审更新 §2 状态列与 §3 声明：一条端到端样例 + "能跑通到第几阶段"的如实声明。样例现有两条：单机 CPU Throttling（system-monitor 全九阶段）与**跨组件 Pod→内核下钻**（2026-12-15 kind 实测，[demos/2026-12-15-pod-to-kernel-drilldown.md](./demos/2026-12-15-pod-to-kernel-drilldown.md)，覆盖发现→定位→采集→分析（证据定位根因候选）→审批（诊断凭证）→执行（探针挂载/卸载）→验证（证据回执），沉淀阶段未走）。
- 禁止出现"文档声称已闭环但代码未打通"：状态标注必须有合入 main 的实现或活跃 issue 佐证；闭环整体验收见 [ROADMAP.md](./ROADMAP.md) v1.0 门槛 #8（≥30 类故障用例）。
