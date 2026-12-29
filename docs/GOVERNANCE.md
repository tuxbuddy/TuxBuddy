# TuxBuddy 组织治理（GOVERNANCE）

> 状态：生效中（随组织演进滚动修订）· 最后核对：2026-12-27（产品范围与写权限）

本文定义 TuxBuddy 组织（github.com/TuxBuddy）的决策机制、评审流程、贡献与发布规则。组织级架构见 [ARCHITECTURE.md](./ARCHITECTURE.md)，版本演进见 [ROADMAP.md](./ROADMAP.md)，跨仓兼容规则见 [COMPATIBILITY.md](./COMPATIBILITY.md)，安全问题见 [SECURITY.md](./SECURITY.md)。

## 1. 仓库地图与所有权

下表列出组织的 15 个活跃仓。按 [ADR-0003](./ADRs/ADR-0003-product-scope.md) 纳入的 KuBuddy 三个组件仓已恢复 `kubuddy-*` 名称，独立文档站由 `kubuddy` 仓维护。原短名仓库地址保留跳转，避免复用原名。原 `manage` 仓已改名为 `deploy`，保留原提交、标签和议题。旧 `ai` 私有仓已只读归档，仍可按原权限检出。新部署、备份和安装测试在 `deploy/ai` 维护。产品与页面分工见 [RFC-0003](./RFCs/RFC-0003-product-repositories-console.md)。

| 仓库 | 定位 | 维护归属 |
| --- | --- | --- |
| [TuxBuddy/TuxBuddy](https://github.com/TuxBuddy/TuxBuddy) | 组织品牌、治理文档、统一契约规范（本仓） | 组织维护者 |
| [tuxbuddy.github.io](https://github.com/TuxBuddy/tuxbuddy.github.io) | 官网（纯静态，无构建） | 组织维护者 |
| [manage-service](https://github.com/TuxBuddy/manage-service) | 分布式系统观测与健康管理服务（控制面，Go） | manage 套件维护者 |
| [manage-agent](https://github.com/TuxBuddy/manage-agent) | 通用 Linux 系统观测 Agent（Go） | manage 套件维护者 |
| [manage-plugins](https://github.com/TuxBuddy/manage-plugins) | Manage 插件仓：插件 SDK、协议契约、共享库（bpfevent/policy）与内置插件（2026-12-24 自 manage-agent/plugins 拆出，保留提交历史） | manage 套件维护者 |
| [manage-frontend](https://github.com/TuxBuddy/manage-frontend) | TuxBuddy 控制台，负责部门工作台、资产归属、观测、安全和运维 | manage 套件维护者 |
| [deploy](https://github.com/tuxbuddy/deploy) | Manage 组合发行、Ark 接入、[独立 AI](https://github.com/tuxbuddy/deploy/tree/main/ai)、[安装文档](https://tuxbuddy.github.io/deploy/) | Manage 与 AI 套件维护者 |
| [ai-service](https://github.com/TuxBuddy/ai-service) | Linux 智能诊断服务（Go：会话/工具编排/诊断/MCP） | AI 套件维护者 |
| [ai-agent](https://github.com/TuxBuddy/ai-agent) | AI 原生 Linux 终端助手（TUI，Go） | AI 套件维护者 |
| [system-monitor](https://github.com/TuxBuddy/system-monitor) | 专业系统性能诊断工具（Rust + MCP） | system-monitor 维护者 |
| [tuxbuddy/ark](https://github.com/tuxbuddy/ark) | 独立维护和发布的轻量 CMDB，仓库公开，管理业务归属、关系和变更。详见 [Ark 实施基线](./specs/2026-12-19-cmdb-ark-design.md) | 组织维护者 |
| [kubuddy-service](https://github.com/tuxbuddy/kubuddy-service) | 独立集群接入、权限、变更计划、审批与审计 | KuBuddy 服务端维护者 |
| [kubuddy-frontend](https://github.com/tuxbuddy/kubuddy-frontend) | 集群控制台、工作负载视图及授权交互 | KuBuddy 控制台维护者 |
| [kubuddy-sdk](https://github.com/tuxbuddy/kubuddy-sdk) | 对外契约、受限观察客户端与兼容样例 | KuBuddy SDK 维护者 |
| [kubuddy](https://github.com/tuxbuddy/kubuddy) | 集群产品文档、安装模板、配对版本与旧入口迁移 | KuBuddy 文档维护者 |

规则：

- 每个仓库至少一名具名维护者，对本仓代码与发版负责；维护者变更需在组织级记录。
- 跨两仓以上的改动（契约、协议、语义），必须先在本仓走 RFC/规范评审（见 §3），再分仓实现。

### 1.1 新仓库准入与拆仓判据（[TuxBuddy#7](https://github.com/TuxBuddy/TuxBuddy/issues/7)，2026-12-15）

**总原则**（2026-12-13 组织级评审 §七）：**短期不继续大量创建新仓库**。新仓默认不建；拆仓/新仓提议一律走 §2 L3 组织评审，并须通过本节判据。

**A. 拆仓 / 新仓判据**（全部满足才立项，缺一即留在现有仓内演进）：

1. **独立消费者**：存在「不安装主产品也要单独使用它」的真实消费方（外部用户或跨产品线），且该消费方不随主仓发版而获取；
2. **独立发布节奏**：需要与主产品不同的版本号或发布窗口（例：契约需独立版本化供生态按版本消费、组件需独立 LTS 线）；
3. **独立维护责任**：有具名维护者愿意单独承担该仓的 CI、评审与运维；
4. **低耦合**：与主仓的耦合低于阈值——连续两个发布周期内，跨仓同步变更占该模块全部变更 ≤ 1/3，且共享逻辑已收敛到独立 SDK / 契约层（而非靠跨仓同时改两处维持）；
5. **体量**：代码量 ≥ 5k 行，或独立 CI 时长显著拖慢主仓流水线。体量本身不构成拆仓理由，须与 1–3 同时满足。

**B. `docs/specs/`（四套契约规范）的去留**：**暂留本仓**，随 #1 治理骨架走，契约变更走 §3 RFC 在本仓评审。评估独立成 specs 仓的触发条件（满足其一即上 L3 评审）：

- 契约需要独立于组织文档的版本号与发布节奏（外部生态按契约版本对齐实现）；
- 出现本仓以外的第一方维护者承担契约评审；
- 契约文件的变更频率使组织文档评审成为发版瓶颈。

**C. cli 的边界**：只有面向**用户**的自动化入口（用户在终端显式安装、脱离服务端独立使用）才允许独立成仓；部署 / 运维 / CI 脚本分别留在 `deploy/scripts` 与 `deploy/ai/scripts`，与部署物同仓版本化，不得另立仓库。判定问句：*删掉这个 CLI 后，manage 套件的部署与运维是否仍完整？* 是 → 不独立。

**D. 暂不创建清单**（2026-12-13 评审 §七结论落档；重复提议直接引用本表，不再重辩）：

| 提议仓库 | 结论 | 理由 |
| --- | --- | --- |
| kube-agent | 不创建 | K8s 只读观测由 manage-agent（DaemonSet/systemd 入节点）+ 节点侧 CRI 采集承载，无独立控制面（ARCHITECTURE.md §4、TuxBuddy#9） |
| gateway | 不创建 | 接入网关是 manage-service 的传输层（agent 端点 / 旧协议兼容面），不构成独立产品 |
| observability | 不创建 | 观测能力按产品线分布在 manage-service / manage-agent / system-monitor；中央仓只会制造第二真相源 |
| workflow | 不创建 | 任务编排属 manage-service ops task 领域；通用工作流引擎在 §2.1「不做」边界内 |
| alert | 不创建 | 通用告警平台不做（TuxBuddy#19）；轻量规则与外部集成留在 manage-service |
| iam | 不创建 | 认证授权是 manage-service auth 域；组织无独立身份产品规划 |
| harness | 不创建 | AI Harness 复用 goagent-kernel / goagent-runtime 上游，不另造轮子（TuxBuddy#16 约定） |

## 2. 决策分层

| 层级 | 内容 | 载体 | 评审方 |
| --- | --- | --- | --- |
| L1 仓库内 | 本仓实现细节、bug 修复、文档同步 | 普通 issue + PR | 本仓维护者 |
| L2 跨仓契约 | Resource / Task / Evidence / Capability 四套契约、协议字段、状态机语义 | 本仓 `docs/specs/` 规范 + RFC | 组织级评审 |
| L3 组织方向 | 路线图阶段、新仓库/新平面、许可证与合规 | 组织评审会 → issue + ADR | 组织维护者 |

- 组织级评审结论必须落为 issue（追踪）与文档（结论），不留在会外记录里。
- 路线图只引用 issue，不复制内容；阶段推进以 issue 关闭为准。

### 2.1 产品能力范围与需求准入（Linux-first，[TuxBuddy#8](https://github.com/TuxBuddy/TuxBuddy/issues/8)）

新需求准入判据（一票否决）：**这项能力能否帮助用户更好地了解、诊断或维护 Linux 系统？** 不能则不进核心。

| 能力 | 战略定位 |
| --- | --- |
| Linux / eBPF 系统观测、系统性能分析（CPU/内存/IO/磁盘/网络诊断）、硬件健康与故障预测、进程/线程/Cgroup、容器系统观测、AI 系统故障诊断 | 核心 |
| 操作系统资产管理、系统配置与巡检、补丁管理、Kubernetes Node / Pod 观测 | 重要 |
| RPM / DEB 软件仓库 | 可选模块 |
| 集群、工作负载、Helm、Ingress 与 RBAC 管理 | 独立产品 KuBuddy 负责集群内的变更与审批。Manage 仅做只读观测，见 [ADR-0003](./ADRs/ADR-0003-product-scope.md) |
| 通用 DevOps / CI/CD、公有云资源生命周期、通用 CMDB、通用 AI Agent 平台 | **不做** |
| 轻量 CMDB（[Ark](./specs/2026-12-19-cmdb-ark-design.md)） | TuxBuddy 组织内的独立协作服务，按需接入 Manage，保持独立台账与权限范围 |
| 全链路 APM、通用告警平台 | 对接外部平台 / 轻量规则集成 |

- **Manage 的 Kubernetes 边界**　只做系统观测（Pod → Cgroup → Process → Linux Kernel 资源关联），接入一律只读；「部署在 K8s 中」（交付方式）≠「观测 K8s」（观测场景）。详见 [ARCHITECTURE.md](./ARCHITECTURE.md) §4。
- **CMDB 边界**　Ark 独立存储和发布，只读同步 Manage 主机与环境。[RFC-0002](./RFCs/RFC-0002-manage-ark.md) 在单部门试运行归属查询，跨仓接口按 L2 评审。告警规则、通知与处置归 Manage。
- 本表与 ARCHITECTURE.md §4 边界表互为镜像，一致性纳入 §6 文档核对；偏离本表的需求须经 L3 组织评审并落 ADR。
- 各产品的责任仓见 §1。KuBuddy 可独立使用，未获 L2 采纳的联动保持关闭。

## 3. RFC 与 ADR 流程

- **RFC**（`RFCs/`）：任何跨仓契约变更、破坏性协议变更、新增平面组件，先提 RFC。生命周期：`Draft → Review → Accepted/Rejected → Implemented`。模板见 [RFCs/template.md](./RFCs/template.md)。
- **ADR**（`ADRs/`）：已做决策的留档（含背景、备选、后果），编号递增、只增不改（推翻用新 ADR 标记 supersede）。模板见 [ADRs/template.md](./ADRs/template.md)。
- 已采纳的契约语义写入 `docs/specs/`；规范与实现 issue 双向引用（规范里列实现 issue，实现 issue 里回链规范）。

## 4. 贡献流程

1. Fork 或特性分支（分支名建议 `feat/...`、`docs/...`、`fix/...`），不从 `main` 直接提交。
2. Commit message 遵循各仓现行约定（如 `docs(xxx): 摘要` / `feat(scope): 摘要`），一次提交一个主题。
3. PR 必须关联 issue；跨仓 PR 在描述中互链。
4. 评审标准：正确性、与组织文档/契约一致性、安全边界（见 SECURITY.md）、不引入"重复建设"（见 ARCHITECTURE.md §6）。
5. CI 绿（构建、单测、lint）方可合并；无 CI 的仓库由维护者手动验证并在 PR 说明验证方式。
6. **oekit/oagentkit 版本矩阵**（TuxBuddy#45）：五个 Go 仓（manage-service、manage-agent、ai-service、ai-agent、ark）各持同口径 `scripts/oekit-version-matrix.txt`（钉版矩阵单一事实源）+ `scripts/check-oekit-drift.sh`（require/toolchain 三方对拍），CI `deps-drift` job 漂移即红。真相源以各仓矩阵文件为准（与 manage-service / 兄弟仓当前采用组合对齐）；升级 oekit 必须与矩阵文件同 PR，升级 PR 附 CI 绿 + 关键用例证据（判据同 manage-service#27）。

## 5. 发布流程

- 各仓独立版本与 Release；manage 套件与 AI 套件的**跨仓组合分发**以统一发行清单为准（见 [COMPATIBILITY.md](./COMPATIBILITY.md) 和 [deploy/release.yaml](https://github.com/tuxbuddy/deploy/blob/main/release.yaml)）。
- 发布物完整性要求：sha256 校验和必备；仓库元数据 GPG 签名（manage-service 已实现）；SBOM 与制品签名按 tuxbuddy/deploy#3 推进。
- 破坏性变更不得随常规版本发布，须走 RFC + 兼容窗口（见 COMPATIBILITY.md §5）。

## 6. 文档维护机制

- 本仓 `docs/` 是组织级文档的唯一权威来源；各仓 README 应链接组织级架构与路线图（逐仓补齐，追踪于 tuxbuddy/TuxBuddy#1 验收项）。
- 文档与实现漂移通过两种方式修正：实现变更的 PR 同步更新对应文档；组织级评审定期核对（docs 与各仓当前实现一致性）。
- **如实原则**：文档不得声称未实现的能力；未打通的链路标注"规划中/外部依赖"，参见 [closed-loop.md](./closed-loop.md) 的状态标注约定。
