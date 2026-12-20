# TuxBuddy 组织架构（ARCHITECTURE）

> 状态：生效中 · 最后核对：2026-12-20（补入独立姊妹仓 ark；其余沿用 2026-12-13 与各仓 main 分支实现对照）

TuxBuddy 是 **AI-Native Linux 系统可观测与故障诊断生态**（AI-Native Linux System Observability & Diagnostics Ecosystem）。Linux 是核心 · eBPF 是技术壁垒 · Kubernetes 是观测场景 · AI 是诊断与分析能力的放大器。本文给出组织级架构：五平面职责边界、组件地图、产品边界、关键不变量与"不重复建设"清单。端到端业务视角见 [closed-loop.md](./closed-loop.md)，契约规范见 [specs/](./specs/)。

## 1. 五平面总览

```
   用户 / AI 客户端
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│ ① 交互平面                                               │
│    manage-frontend（控制台） · ai-agent（终端 TUI）       │
│    system-monitor GUI/TUI · CLI（规划）                   │
└───────────────┬─────────────────────────────────────────┘
                ▼
┌─────────────────────────────────────────────────────────┐
│ ② AI 智能平面（ai-service）                               │
│    会话 / ReAct 工具编排 / diaglite+diagagent 诊断        │
│    MCP 工具目录 / 记忆 / 技能 / 知识库检索                 │
└───────┬─────────────────────────────────────┬───────────┘
        │ 业务工具（只读查询为主，按能力声明）    │ 审批后的动作请求
        ▼                                     ▼
┌─────────────────────────────────────────────────────────┐
│ ③ 管理控制平面（manage-service）                          │
│    REST /api/v1 · 节点资产/用户项目/私有仓库/任务/审计     │
│    部署仓：manage（Compose/systemd/Helm + 文档站）        │
│           ai（AI 套件部署 + 产品站）                      │
└───────┬─────────────────────────────────────────────────┘
        │ 注册/心跳/任务下发（HTTP /api/v1，旧 TCP/tRPC 走兼容层）
        │ 指标 / 证据 / 制品 上报
        ▼
┌─────────────────────────────────────────────────────────┐
│ ④ 节点数据与执行平面                                      │
│    manage-agent（Go：插件体系 + 任务执行，                │
│       规划中：eBPF Sensor，见 manage-agent#1 RFC）        │
│    system-monitor（Rust：主机观测/调度/诊断 + MCP 33 工具）│
│    bianque（存量组件，迁移评估中）                         │
└───────────────┬─────────────────────────────────────────┘
                ▼
┌─────────────────────────────────────────────────────────┐
│ ⑤ 基础设施资源平面                                        │
│    SQLite / MySQL / PostgreSQL · Redis · ClickHouse      │
│    S3（制品/对象存储，规划）· Prometheus / DeepFlow（外部）│
└─────────────────────────────────────────────────────────┘
```

## 2. 组件地图（仓库 ↔ 平面）

| 仓库 | 语言/技术 | 平面 | 职责 | 状态 |
| --- | --- | --- | --- | --- |
| manage-service | Go · Hertz + oekit | ③ 控制平面 | 控制面单二进制：节点注册/心跳/准入、用户/项目/角色、RPM+DEB 私有仓库（同步/发布/GPG 签名）、命令与运维任务、指标接入（关系库/ClickHouse）、审计 | 活跃开发 |
| manage-agent | Go | ④ 节点平面 | 受管节点唯一进程：采集插件（os-monitor/sysinfo-collector）+ eBPF Sensor（内核能力探测 + 多内核探针 + 遥测管道）+ 运维任务执行 + 仓库配置应用 | 活跃开发 |
| manage-frontend | Vue 3 + Vite + TDesign | ① 交互平面 | `/manage/*` 新控制台（资产/仓库/命令/指标） | 活跃开发 |
| manage | Markdown / Compose / systemd / Helm | ③ 控制平面（部署） | manage 套件部署物与文档站（tuxbuddy.github.io/manage） | 活跃 |
| ai-service | Go · Hertz + oekit | ② AI 平面 | AI 对话（OpenAI 兼容 SSE）、ReAct 工具编排、diaglite 诊断网关 + diagagent、MCP、记忆/技能/知识库 | 活跃开发 |
| ai-agent | Go（TUI） | ① 交互 + ② AI | 终端原生 Agent（沙箱执行/MCP/技能/多子代理）；规划收敛到 goagent-kernel/goagent-runtime（#1） | 活跃开发 |
| ai | Go + 静态站 | ② AI 平面（部署） | ai-service / ai-agent 部署仓 + 产品站 | 维护 |
| system-monitor | Rust + egui/TUI | ④ 节点平面 | Linux 主机观测/调度/探针/诊断会话；MCP 暴露 33 个工具；Evidence Contract 首个实现（#39） | 活跃开发 |
| bianque | Go | ④ 节点平面（遗留） | 存量组件；逐步迁移至 manage 套件或退役 | 维护/评估 |
| ark | Go · Hertz + oekit · GORM（内嵌静态前端） | 五平面外（姊妹仓） | 轻量 CMDB：从 manage-service 只读拉取主机清单、手工维护集群/应用/负责人与 `belongs_to` 关系拓扑、字段级变更历史；Zeus OIDC 登录；独立部署（SQLite/MySQL） | 活跃开发（v0.1.0） |
| TuxBuddy（本仓） | — | 治理 | 品牌、治理文档、契约规范、ADR/RFC | 活跃 |
| tuxbuddy.github.io | HTML/CSS | 门户 | 官网（定位/生态地图/使用路径） | 活跃 |

## 3. 平面职责边界

1. **交互平面**：一切人机入口。控制台（manage-frontend）、终端（ai-agent）、桌面（system-monitor GUI/TUI）。前端不直连节点，只访问控制面 REST `/api/v1` 与 ai-service SSE。
2. **AI 智能平面**：唯一的 AI 会话与编排实现。持有工具目录（`GET /tools`，含 kind/read_only/needs_confirm），通过 manage-service 暴露的业务工具访问控制面数据（ai-service 的 `manage_*` 工具族；manage-service 自建聊天引擎按 manage-service#4 移除）。
3. **管理控制平面**：唯一的节点权威。持有节点身份（注册/心跳/准入）、任务编排（Task Domain）、软件仓库、审批与审计。AI 平面对节点的任何动作请求必须经控制面（工具接口），不得旁路。
4. **节点数据与执行平面**：只与控制面通信（manage-agent："仅连接 gateway，不直连任何其他后台服务"）。采集诚实上报、按本地策略执行动作。system-monitor 是**独立产品线**（本地深度诊断工具），同时是节点侧深度观测/诊断能力来源；与 manage-agent 共享探针产物、内核事件格式、Evidence/Capability Contract 与探针所有权协议，不重复实现主机注册/证书/任务调度（system-monitor#43、manage-agent#6）。
5. **基础设施资源平面**：无业务语义。SQLite/MySQL/PG（控制面/AI 服务主存储）、Redis（会话/确认流）、ClickHouse（指标/直方图，可选）、S3（大制品，规划）、Prometheus/DeepFlow（外部告警与网络观测来源，闭环的"发现"阶段）。

## 4. 产品边界（Linux-first 收敛，2026-12-13 评审，[TuxBuddy#8](https://github.com/TuxBuddy/TuxBuddy/issues/8)）

新需求判断原则：**这项能力能否帮助用户更好地了解、诊断或维护 Linux 系统？** 不能则不进核心。

> 本表与 [GOVERNANCE.md](./GOVERNANCE.md) §2.1 能力准入表**逐行互为镜像**，一致性由 `scripts/check-docs.py` 门禁校验（改一处必须同步另一处）。

| 能力 | 定位 |
| --- | --- |
| Linux / eBPF 系统观测、系统性能分析（CPU/内存/IO/磁盘/网络诊断）、硬件健康与故障预测、进程/线程/Cgroup、容器系统观测、AI 系统故障诊断 | 核心 |
| 操作系统资产管理、系统配置与巡检、补丁管理、Kubernetes Node / Pod 观测 | 重要 |
| RPM / DEB 软件仓库 | 可选模块 |
| Kubernetes 集群生命周期管理 / 应用发布 / Helm / Ingress / RBAC 管理、通用 DevOps / CI/CD、公有云资源生命周期、通用 CMDB、通用 AI Agent 平台 | **不做** |
| 轻量 CMDB（[ark](https://github.com/tuxbuddy/ark)，组织姊妹仓） | 姊妹仓（TuxBuddy 产品线外；不改变「通用 CMDB 不做」） |
| 全链路 APM、通用告警平台 | 对接外部平台 / 轻量规则集成 |

- **Kubernetes 观测边界**：K8s 只做系统观测（Pod → Container/Cgroup → Process/Thread → Linux Kernel 资源关联），接入一律只读（Metadata Collector + 只读 RBAC），不做写操作面；下钻判据链见 [pod-to-kernel-drilldown.md](./pod-to-kernel-drilldown.md)，详见 [TuxBuddy#9](https://github.com/TuxBuddy/TuxBuddy/issues/9)。"部署在 K8s 中"（交付方式）与"观测 K8s"（观测场景）是两个独立能力。
- **CMDB 边界（ark）**：TuxBuddy 产品线仍**不做通用 CMDB**；组织另设独立姊妹仓 [ark](https://github.com/tuxbuddy/ark)（轻量资产台账，v0.1.0，设计与范围见 [specs/2026-12-19-cmdb-ark-design.md](./specs/2026-12-19-cmdb-ark-design.md)），**不属三条产品线、不在五平面内**，与 TuxBuddy 产品代码零耦合（仅共享 oekit 库）。它与产品线的唯一事实集成是只读拉取 manage-service 主机清单（`GET /api/v1/agents`，服务账号 `X-API-Key` 的 read 范围，默认 5 分钟），不改 manage-service / manage-agent / manage-frontend；集群、应用、负责人及其归属关系在 ark 手工维护，变更留字段级历史。在线状态时序与告警仍归 TuxBuddy / bianque，ark 不承担。
- **三条产品线**：Manage（集中式系统观测与运维）· System Monitor（独立深度诊断工具）· TuxBuddy AI（智能诊断助手），可独立或组合使用。
- **资源分配**：前期约 75% 研发资源投入 manage-agent / manage-service / system-monitor——系统观测先做专业，AI 才有技术壁垒。

## 5. 关键不变量

1. **AI 不得绕过控制面直接操作生产节点。** 高风险动作必须走统一权限、审批、执行与审计链路（控制面 → 节点）。ai-service 对节点只持有控制面暴露的业务工具接口（manage-service#4、manage-service#9 §5）。
2. **节点本地策略优先于控制面策略。** 控制面可收紧、不可放宽本地策略；超出本地策略的动作节点侧回执 `DENIED_BY_LOCAL_POLICY`（manage-agent#29、manage-agent#6）。
3. **默认只读、最小权限。** manage-agent 默认不执行远程命令（`execute_commands: false`）；system-monitor MCP 默认只读，写操作需 `--mcp-policy=confirm|trusted`，L3 动作需一次性审批凭证。
4. **证据诚实。** 证据必须携带 `quality`（valid/stale/unsupported/error）与原因；"不支持"不得伪装为正常值（system-monitor #39、manage-service#8 §5）。
5. **副作用动作必须幂等可对账。** 任务携带 `task_id / attempt_id / fencing_token`；副作用任务重试前必须先对账（manage-service#3、manage-agent#3）。
6. **能力先声明、后使用。** 能力必须以机器可读清单暴露（插件 manifest、MCP 工具目录），未声明的能力不可被发现与调用（Capability Contract，见 specs/capability-contract.md）。

## 6. 标杆闭环

组织以"一次故障从发现到沉淀"的九阶段闭环作为产品差异化主线（发现→定位→采集→分析→规划→审批→执行→验证→沉淀），逐阶段的组件映射与当前状态见 [closed-loop.md](./closed-loop.md)。

## 7. "不重复建设"清单

以下能力优先复用现有实现，不新建仓库、不另起炉灶：

| 能力 | 复用对象 | 说明 |
| --- | --- | --- |
| IAM（用户/项目/角色） | manage-service（用户、项目成员、JWT、超管/项目管理员模型） | 不再引入独立 IAM 组件 |
| Agent Harness（会话/流式/工具编排/取消） | goagent-kernel / goagent-runtime | ai-agent#1 与 ai-service#3 收敛方向；业务仓不自研 Agent Loop |
| 工作流引擎 | Task Domain（manage-service#3）+ ai-service 编排 | 先以统一任务状态机与诊断编排满足需求 |
| 告警平台 | manage-service 内建轻量规则引擎（manage-service#10） | 有界、可审计；不新建独立告警仓 |
| 节点深度观测 | system-monitor + manage-agent 插件体系（manage-agent#6） | system-monitor 以插件/同一能力模型并入，不重复实现主机注册/证书/任务调度 |

新建仓库的门槛：现有组件无法承载、且经过组织级评审（L3）+ RFC 通过。

## 8. 契约与协议

四套统一契约（Resource / Task / Evidence / Capability）的规范文本位于 [specs/](./specs/)；跨仓版本兼容规则见 [COMPATIBILITY.md](./COMPATIBILITY.md)。规范只定义接口与语义，不规定实现方式。

外部 Agent 协议（ACP / A2A）当前**只评估、不实现**：评估记录（候选协议对比、与现有形态的契合点与成本、若二选一优先评估 ACP 的建议、重评触发条件、明确不做的事）见 [ai-agent/docs/agent-protocols.md](https://github.com/tuxbuddy/ai-agent/blob/main/docs/agent-protocols.md)。任何落地动作需先另立 issue 并重新评估（跟踪单 ai-agent#7）。
