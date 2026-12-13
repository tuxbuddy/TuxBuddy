# 智能运维闭环（CLOSED LOOP）：发现 → 定位 → 采集 → 分析 → 规划 → 审批 → 执行 → 验证 → 沉淀

> 状态：生效中 · 来源：组织级评审（tuxbuddy/TuxBuddy#5）· 组件现状核对：2026-12-14（各仓 main；定位口径对齐 Linux-first 收敛 [TuxBuddy#8](https://github.com/TuxBuddy/TuxBuddy/issues/8)）
>
> **如实声明**：本文标注每阶段的"已具备 / 部分具备 / 规划中 / 外部依赖"。组织不允许"文档声称已闭环但代码未打通"；未打通的阶段如实标注，并在 §4 给出断点跟踪。

## 1. 为什么是闭环

相对于传统主机管控平台（资产 + 命令 + 图表），TuxBuddy 的差异化是**一次故障从发现到沉淀的完整链路**：告警进来，资源定位，证据采集，AI 归因，人审批，节点执行，指标验证，案例沉淀。当前各仓具备闭环的局部能力，端到端链路依赖本文定义与各阶段 issue 追踪。

## 2. 九阶段定义（责任组件与当前状态）

| # | 阶段 | 负责组件 | 输入 → 产出 | 当前状态 |
| --- | --- | --- | --- | --- |
| 1 | 发现 | Prometheus / DeepFlow（外部）；manage-service 告警规则（规划） | 监控数据 → 告警事件 | **规划中 + 外部依赖**：外部接入契约未定义（§4 断点①）；控制面规则引擎规划中（[manage-service#10](https://github.com/TuxBuddy/manage-service/issues/10)）；system-monitor 桌面侧有本地告警阈值 |
| 2 | 定位资源 | manage-service | 告警事件 → 受影响主机 / Pod（resource_id） | **部分具备**：可按实例/IP 定位主机；Resource Contract 落地前 IP 是主标识（[manage-service#6](https://github.com/TuxBuddy/manage-service/issues/6)） |
| 3 | 采集 | system-monitor；manage-agent 插件 | resource_id → PSI / cgroup / 调度证据、指标、内核事件 | **已具备（单机）/ 部分具备（节点通道）**：system-monitor 已实现 PSI、cgroup、探针与诊断会话（[system-monitor#39](https://github.com/TuxBuddy/system-monitor/issues/39)）；manage-agent L1 插件指标已通；eBPF Sensor 已落地（调度/块 IO/TCP/OOM/回收/VFS/IRQ 等多探针，#10–#23），深度按需诊断（On-CPU/Off-CPU）在建（[manage-agent#16](https://github.com/TuxBuddy/manage-agent/issues/16)）；直方图/事件摄取已实现（[manage-service#8](https://github.com/TuxBuddy/manage-service/issues/8)） |
| 4 | 分析 | ai-service | 证据链 → 根因假设 + 证据引用 | **部分具备**：diaglite/diagagent 多轮 LLM 诊断已实现；证据驱动编排（结论必须引用 evidence_id）规划中（[ai-service#5](https://github.com/TuxBuddy/ai-service/issues/5)） |
| 5 | 规划 | ai-service | 根因 → 修复计划 + 风险等级 | **局部具备（单机）**：system-monitor 诊断会话含 `diag_submit_plan`；统一的计划结构 / risk_level 标准未定（依赖 [capability-contract](./specs/capability-contract.md)） |
| 6 | 审批 | manage-service（目标）；system-monitor mcp-approve（单机已实现） | 计划 → 授权凭证 | **局部具备（单机 MCP 内）**：system-monitor 已有一次性审批凭证 + 审计；控制面侧"凭证绑定具体执行参数"规划中（[manage-agent#6](https://github.com/TuxBuddy/manage-agent/issues/6)、[manage-service#9](https://github.com/TuxBuddy/manage-service/issues/9)）（断点③） |
| 7 | 执行 | manage-agent；system-monitor（单机） | 授权凭证 + 参数 → 执行记录 | **部分具备**：命令/运维任务通道已实现（默认关闭，需显式开启）；诊断类任务（TTL、取消即卸载探针、制品回传）规划中（[manage-service#9](https://github.com/TuxBuddy/manage-service/issues/9)） |
| 8 | 验证 | system-monitor / Prometheus | 修复前后指标 → 验证结论 | **局部具备（单机）**：诊断会话含 `diag_verify`；跨系统的"修复前后指标对比"标准任务未建（[manage-service#31](https://github.com/tuxbuddy/manage-service/issues/31)） |
| 9 | 沉淀 | ai-service | 执行与验证记录 → 故障案例 / Runbook | **部分具备**：机器记忆、技能、知识库检索已实现；"案例 ↔ 证据链 ↔ 任务"的结构化沉淀未建（[ai-service#7](https://github.com/tuxbuddy/ai-service/issues/7)） |

状态口径：**已具备** = 实现已合入 main 且有验收；**部分/局部具备** = 关键子能力已实现、契约或跨组件链路未通；**规划中** = 只有 issue，无实现；**外部依赖** = 依赖组织外系统。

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

| 链路 | 可跑通范围（2026-12-13） |
| --- | --- |
| **单机链路**（system-monitor 自身 + MCP 客户端） | 九阶段全部：本地阈值告警 → 本机定位 → PSI/cgroup/探针采集（#39 结构化证据）→ LLM 分析（diagagent / 任意 MCP 客户端）→ `diag_submit_plan` → `diag_approve`（一次性凭证）→ `diag_execute` → `diag_verify` → 案例存留本地。**能跑通到"审批"及之后** |
| **跨组件链路**（控制面 → 节点 → AI） | 可达"采集 + 人工执行"：manage-agent L1 指标 → 控制面图表；人工下发的命令/运维任务可执行并回执。ai-service 的 `manage_*` 工具可只读查询节点/资产并经 user_confirm 流走工具确认。**自动联动（发现→定位→自动采集）与 eBPF 深度诊断未打通**，分别依赖 manage-service#10、manage-agent#1/#16、manage-service#8/#9 |

## 4. 断点与跟踪（闭环三大缺口）

| 断点 | 缺什么 | 跟踪 |
| --- | --- | --- |
| ① 告警事件如何进入 | 外部系统接入契约（Prometheus/Alertmanager/DeepFlow → 统一告警事件）；控制面规则引擎与自动诊断联动 | [manage-service#10](https://github.com/TuxBuddy/manage-service/issues/10)；外部接入 [TuxBuddy#19](https://github.com/TuxBuddy/TuxBuddy/issues/19)（External Observability Platform Integration） |
| ② 证据如何串成链 | Evidence Contract 全链路：evidence_id 贯通采集 → 分析 → 结论；直方图/事件摄取 | 已实现：[system-monitor#39](https://github.com/TuxBuddy/system-monitor/issues/39)；规划：[manage-service#8](https://github.com/TuxBuddy/manage-service/issues/8)、[ai-service#5](https://github.com/TuxBuddy/ai-service/issues/5) |
| ③ 审批凭证如何绑定执行 | 审批凭证 ↔ Capability 声明 ↔ 具体参数的三方绑定；节点本地策略拒绝权 | [manage-agent#6](https://github.com/TuxBuddy/manage-agent/issues/6)、[manage-agent#29](https://github.com/TuxBuddy/manage-agent/issues/29)、[manage-service#9](https://github.com/TuxBuddy/manage-service/issues/9) |

配套契约规范见 [specs/](./specs/)（Resource / Task / Evidence / Capability）；阶段推进与里程碑归属见 [ROADMAP.md](./ROADMAP.md)（Linux-first 五阶段：L1→L2 联动提前至 v0.2，证据驱动诊断与工作台在 v0.8，生态接入为并行 P2 Epic）。

## 5. 验收方式

- 每次组织级评审更新 §2 状态列与 §3 声明：一条端到端样例（当前为单机 CPU Throttling）+ "能跑通到第几阶段"的如实声明。
- 禁止出现"文档声称已闭环但代码未打通"：状态标注必须有合入 main 的实现或活跃 issue 佐证；闭环整体验收见 [ROADMAP.md](./ROADMAP.md) v1.0 门槛 #8（≥30 类故障用例）。
