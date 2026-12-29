# 90 天执行清单

[整体规划](README.md) · [设计草案](contracts.md) · [基线与门槛](evidence.md) · [年度总议题](https://github.com/tuxbuddy/TuxBuddy/issues/36) · [按仓查找](#repos)

A、B、C 分别对应采纳后第 1–30、31–60、61–90 天。表内链接指向实际议题。第一项为本任务主要跟踪入口，其他链接为协作或关联项。P0 阻塞相应能力的承诺，P1 在前置条件满足后推进。优先级只用于本轮排期，各仓已有标签与分派保留。人日为估算，按任务编号计一次，不按议题数量相乘。

**进展**　A 组 9 项 P0 的报告和原议题见[第一阶段 P0 验收](p0-results.md)。另两项 P1 中，A08 已完成隔离验证，A09 已交付面板和观察工具，尚待 5 位首次使用者独立操作。详见 [A08 验收与 A09 试用步骤](a08-a09.md)。下表保留初始排期和验收判据，后续的组合发布、双集群试验和新手观察单独计数。

## 1. 先看资源约束

按每阶段 20 个工作日、可投入 70% 估算。三个方向各 1 个全职当量，即各 14 个有效人日。平台负责 Go 服务和契约，交付负责 Agent、插件、测试环境和恢复，集成负责 UI、SDK 验证与用户试用。每个方向可由不同人兼任。需要不同技能时，应按工时分摊，不能把同一人算两次。

| 阶段 | 平台 | 交付 | 集成 | 已排人日 | 可用人日 | 机动人日 |
|---|---:|---:|---:|---:|---:|---:|
| A 第 1–30 天 | 13 | 14 | 13 | 40 | 42 | 2 |
| B 第 31–60 天 | 14 | 13 | 13 | 40 | 42 | 2 |
| C 第 61–90 天 | 13 | 14 | 13 | 40 | 42 | 2 |
| 合计 | 40 | 41 | 39 | 120 | 126 | 6 |

**三个方向同时推进。** 同一格从左到右执行。括号内为每阶段第几个有效工作日，三个阶段均从 1 重新计数。按 70% 可投入折算后，每阶段只排到第 14 个有效工作日。跨方向仍须先取得前置结果。外部授权、环境排队、故障修复和审批等待会改变日期。人日够用不保证按时完成。

| 方向 | A | B | C |
|---|---|---|---|
| 平台 | A04（1–3） → A01（4–5） → A07（6–9） → A08（10–13） | B05（1–4） → B04（5–7） → B06（8–11） → B07（12–14） | C04（1–4） → C05（5–8） → C06（9–13） |
| 交付 | A02（1–5） → A06（6–9） → A10（10–14） | B01（1–5） → B02（6–9） → B03（10–13） | C01（1–6） → C02（7–11） → C03（12–14） |
| 集成 | A03（1–3） → A05（4–6） → A11（7–9） → A09（10–13） | B10（1–3） → B08（5–10） → B09（11–14） | C09（1–3） → C07（5–9） → C08（10–14） |

关键安排是 A04 结束后做 A05，A02 结束后做 A07，A06 和 A07 都完成后再做 A10。B05 和 B08 先后验证集群归属。C09 在第三段开始就预填证据，C03 在阶段末根据已拿到的结果决定可支持的范围。可选试点若仍未完成，记为未测，基础版按自己的发布条件评审。

**哪些延迟会改变范围。** A02 完成后，A06 和 A07 并行，二者都完成才能做 A10。这条路径占满 14 个有效工作日。A02 晚一天就要调整升级演练的日期。第二段集成在第 4 个有效工作日等 B05，第三段在同一天等 C04。这两天可用来整理样例和环境，无法平均分给其他方向。若持续负载或恢复演练超时，先停 C07 与 C08 新增入口，保留拒绝路径、历史证据和部署回退。

### 缩编后具体做什么

**一个人时**，只承诺 A 组 40 人日。第一个月执行 A01 → A02 → A03 → A11，共 13 人日，先恢复公开入口并标明候选版本。第二个月执行 A04 → A05 → A06 → A07，共 14 人日。第三个月执行 A10 → A08 → A09，共 13 人日。外部等待时先做不依赖它的任务。若主机升级存在阻塞，优先完成 A10，并将未验证的 KuBuddy 组合保留在候选清单。

**两个人时**，按每人 42 个有效工作日重新排 A、B 两组。以下示例允许两人分担集成测试，每人排 40 天、预留 2 天。这里的有效日从季度第一天连续计数。

| 主要职责 | 有效日 1–20 | 有效日 21–40 |
|---|---|---|
| 平台与 SDK | A03（1–3） → A01（4–5） → A07（6–9） → A04（10–12） → A08（13–16） → A09（17–20） | B05（21–24） → B08（25–30） → B04（31–33） → B06（34–37） → B07（38–40） |
| 交付与试用 | A02（1–5） → A06（6–9） → A11（10–12） → A05（13–15） → A10（16–20） | B10（21–23） → B01（24–28） → B02（29–32） → B03（33–36） → B09（37–40） |

**若季度目标改为优先给出发布判断**，还可以按依赖关系选取工作。17 项 P0 共 66 人日。C09 必须取得 B03 的内核验证与缺口清单，加入这 4 人日后合计 70 人日。B03 在单机基础使用范围内为 P1，进入完整候选评审时须至少提供已测与未测清单。这 70 人日只保证安排了核对工作，无从保证 12 项达标。剩余精力先留给失败修复和用户试用。

**评估追加需求时带上前置项。** 从零启动 C07 的 KuBuddy 实机跳转试点，含必要上游共 27 人日。C08 的告警 AI 建议试点含上游共 29 人日。若已完成 A、B，则只剩 C04 + C07 共 9 人日、C05 + C08 共 9 人日。不能用最后一张页面的 5 人日作为整个试点的预算。

## 2. A 组　让同一版本能复现

| 编号 | 方向与议题 | 本轮工作 | 前置 | 人日 | 交付与判据 |
|---|---|---|---|---:|---|
| A01 P0 | 平台 · [TuxBuddy#36](https://github.com/tuxbuddy/TuxBuddy/issues/36) | 评审产品范围与写权限 | — | 2 | 记录 L3 结论和各仓维护角色。未通过时只做各产品独立发布与验证。 |
| A02 P0 | 交付 · [deploy#57](https://github.com/tuxbuddy/deploy/issues/57) | 分开稳定版与候选清单 | — | 5 | 保留原标签。稳定版可还原，候选版单列。CI 拒绝同一稳定号指向两组摘要。 |
| A03 P0 | 集成 · [TuxBuddy#36](https://github.com/tuxbuddy/TuxBuddy/issues/36) | 登记三仓的分发范围 | — | 3 | 逐项列来源、授权人、允许分发的制品与依据。未决组件退出公开组合包，记录责任角色。 |
| A04 P0 | 平台 · [kubuddy-service#149](https://github.com/tuxbuddy/kubuddy-service/issues/149) · [kubuddy-sdk#21](https://github.com/tuxbuddy/kubuddy-sdk/issues/21) | 验证 KuBuddy 新旧安装边界 | — | 3 | 分别验证旧 Go 路径与新 SDK。0.6.0 用独立空库安装，重建授权。旧实例保持可回切。 |
| A05 P0 | 集成 · [kubuddy-frontend#119](https://github.com/tuxbuddy/kubuddy-frontend/issues/119) · [kubuddy-frontend#62](https://github.com/tuxbuddy/kubuddy-frontend/issues/62) | 验收同版本控制台和服务端 | A04 | 3 | 核对 0.6.0 同版静态包与摘要。重登录后测只读、权限拒绝和回切。缺产物则保留未测。 |
| A06 P0 | 交付 · [manage-agent#139](https://github.com/tuxbuddy/manage-agent/issues/139) | 核对插件拆仓前后的版本 | A02 | 4 | 分别重建旧版内置插件、候选独立插件。记录宿主、子模块和清单摘要，验证禁用及回退。 |
| A07 P0 | 平台 · [manage-service#159](https://github.com/tuxbuddy/manage-service/issues/159) | 复跑告警与复测的四类结果 | A02 | 4 | 同对象改善、未改善、缺测和人工关闭分别验收。晚到、重建和跨部门样本不得替代原对象。 |
| A08 P1 | 平台 · [ark#5](https://github.com/tuxbuddy/ark/issues/5) · [ai-agent#19](https://github.com/tuxbuddy/ai-agent/issues/19) · [TuxBuddy#38](https://github.com/tuxbuddy/TuxBuddy/issues/38) | 复核归属摘要和 SDK 消费端 | — | 4 | 复核六种状态、撤回、跨部门与 Ark 同步。个人终端验证临时读故障、授权拒绝及退出清理。 |
| A09 P1 | 集成 · [manage-frontend#40](https://github.com/tuxbuddy/manage-frontend/issues/40) | 观察首次诊断体验 | A07 | 4 | 先验证无 AI 单机面板。本轮 5 名新手在已装环境独立操作，记录耗时、结果解释和求助。 |
| A10 P0 | 交付 · [deploy#57](https://github.com/tuxbuddy/deploy/issues/57) | 演练固定版本升级与恢复 | A06、A07 | 5 | 无 AI 单机面板可新装。旧组合按需分段升级，验证失败恢复，核对数据、身份、任务和耗时。 |
| A11 P0 | 集成 · [tuxbuddy.github.io#4](https://github.com/tuxbuddy/tuxbuddy.github.io/issues/4) | 修复集群文档与四条官网入口 | A01、A03 | 3 | 优先消除 KuBuddy 安装页的 404。四条路径标明实测版本、限制和替代入口。 |

**阶段决策。** 能否让外部值班人员拿到明确版本，按指南复测且不误读缺失数据？不能时，B 组继续做独立的环境和契约验证，暂停对外扩大试用。版本信息有歧义时以稳定标签快照为准。

### A04、A05、A11 的 KuBuddy 切换验收

| 顺序 | 操作和交付 | 停止条件 |
|---|---|---|
| 保留现状 | 记录原实例的服务端、静态包、数据库、集群清单、角色、回调、观察凭据引用和下游 SDK。保留授权范围内的备份和历史审计 | 旧实例无法独立恢复，或对现有使用者影响不明 |
| 核对发布制品 | 分别核实 0.6.0 控制台 ZIP 与校验文件、同版服务端镜像摘要、Go 消费方使用的新模块路径和标签。旧消费者单独用固定版本复跑 | 只有主分支版本号，静态包与镜像不配套，或要求的新 SDK 无法解析 |
| 并行安装 | 新建独立实例。对每种拟支持的数据库分别用空库跑首次登录、改密、注销、无初始口令重启。复核未登录与未审批事件时间为空，参见 [#148](https://github.com/tuxbuddy/kubuddy-service/pull/148)。再登记集群、回调、组、角色和机器身份。首轮仅做只读验收 | 登录异常、时间被误填、旧库复用、旧权限直接继承、集群身份不唯一，或新旧两边同时有变更任务 |
| 验证再切换 | 重新登录，核对正例和无权反例、受限对象树、旧会话失效与审计。按使用方核准范围切换，单独开放写操作。复查安装页、静态资源和首次使用入口 | 任何错误授权、错对象、遗留在途写任务或恢复验证不通过 |
| 回切 | 冻结新提交，对账在途变更和真实集群状态，再将访问入口与消费方切回原实例。新库隔离保留并记录差异 | 已发生的集群变更不能靠切回旧数据库撤回，须按原审批流程逐项处理 |

**实测结果**　0.6.0 和 0.6.1 均验证了同版静态包、独立空库、重新授权和回切。MySQL、PostgreSQL 分别测过，浏览器使用 PostgreSQL 入口。这两版仅限可信隔离试用。新装按[当前配对说明](https://tuxbuddy.github.io/kubuddy/guide/versions.html)复验列表权限和撤权后的详情清理。Go 消费方保留[三组配对记录](https://github.com/tuxbuddy/kubuddy-sdk/blob/a6b8abbb84dd5bdbc84d9fc24916e0e7d87fdd52/go/examples/release-pair/README.md)，当前[独立样例](https://github.com/tuxbuddy/kubuddy-sdk/blob/83e633203602628f6557de05140892010b78b1b4/go/examples/release-pair/README.md)验证 v0.10.1。

**兼容范围**　[ADR-0003](../../ADRs/ADR-0003-product-scope.md) 已确认跨仓契约沿用[破坏性变更流程](../../COMPATIBILITY.md#5-破坏性变更流程)。本次只验同代新装与原实例回切。未批准就地升级、旧版下线或省略适配与兼容窗口。

## 3. B 组　先证明资源归属和系统开销

[第二阶段 P0 实测与准入结论](phase-b-p0.md) 汇总 B01、B02、B05 和 B06。下表保留排期与责任，原议题继续跟踪跨阶段验收。

[第二阶段 P1 验收记录](phase-b-p1.md) 汇总 B03、B04、B07、B08 和 B09 的结果与缺口。B10 尚未进行真人复测。部署仓的双集群结果按固定提交核对。

| 编号 | 方向与议题 | 本轮工作 | 前置 | 人日 | 交付与判据 |
|---|---|---|---|---:|---|
| B01 P0 | 交付 · [manage-service#118](https://github.com/tuxbuddy/manage-service/issues/118) | 测持续千节点混合负载 | A10 | 5 | 固定一套候选版和数据库。稳态至少 30 分钟，按类报 P99、超时、限流、队列、丢弃及任务结果。 |
| B02 P0 | 交付 · [manage-agent#127](https://github.com/tuxbuddy/manage-agent/issues/127) · [manage-agent#138](https://github.com/tuxbuddy/manage-agent/issues/138) | 测插件与中继故障开销 | A06 | 4 | 覆盖活跃中继、断报积压、插件重启、恢复排空。进程树与 cgroup 分开记账，附开销曲线。 |
| B03 P1 | 交付 · [manage-plugins#8](https://github.com/tuxbuddy/manage-plugins/issues/8) · [deploy#52](https://github.com/tuxbuddy/deploy/issues/52) | 补真实内核的正确性证据 | A06 | 4 | 在两种架构抽查配对、开销、降级。逐项列出十项判据中尚缺的真实环境结果。 |
| B04 P1 | 平台 · [ai-service#50](https://github.com/tuxbuddy/ai-service/issues/50) · [TuxBuddy#37](https://github.com/tuxbuddy/TuxBuddy/issues/37) | 评审单条告警 AI 建议 | A07、A08 | 3 | 冻结可见输入、证据引用、人工反馈及撤权规则。一个正例和五个反例有评审记录。 |
| B05 P0 | 平台 · [kubuddy-service#150](https://github.com/tuxbuddy/kubuddy-service/issues/150) · [TuxBuddy#47](https://github.com/tuxbuddy/TuxBuddy/issues/47) | 评审集群身份和授权映射 | A01、A05 | 4 | 确定来源、集群 UID、绑定有效期、Pod UID 和用户范围。授权缺失时停止返回详情。 |
| B06 P0 | 平台 · [manage-service#160](https://github.com/tuxbuddy/manage-service/issues/160) · [TuxBuddy#35](https://github.com/tuxbuddy/TuxBuddy/issues/35) | 梳理高危动作与审批缺口 | A07 | 4 | 列出动作、凭证、节点拒绝权及审计覆盖。无证据的动作保持受限，出具待补清单。 |
| B07 P1 | 平台 · [ark#5](https://github.com/tuxbuddy/ark/issues/5) · [TuxBuddy#38](https://github.com/tuxbuddy/TuxBuddy/issues/38) | 验证归属数据的质量 | A08 | 3 | 按权限统计未归属、冲突和过期。项目迁移后不返回旧关系。验证停用与重新启用。 |
| B08 P1 | 集成 · [kubuddy-sdk#21](https://github.com/tuxbuddy/kubuddy-sdk/issues/21) · [deploy#34](https://github.com/tuxbuddy/deploy/issues/34) | 在两集群验证同名对象 | B05 | 6 | 以隔离样本核对同名、重建、重调度、迟到、撤权。报告命中、漏采和误归属。误归属为零。 |
| B09 P1 | 集成 · [ai-service#20](https://github.com/tuxbuddy/ai-service/issues/20) | 校准三类真实模型结果 | B04 | 4 | CPU 节流、OOM 和写延迟采用脱敏样本。实测命中、反证、误判、拒答与引用。缺授权则保留未测。 |
| B10 P1 | 集成 · [manage-frontend#40](https://github.com/tuxbuddy/manage-frontend/issues/40) | 复测改进后的首次体验 | A09、A11 | 3 | 另请 5 名新手复测。记录 10 分钟内找到证据的人数，分别复核未改善、缺测和关闭。 |

**阶段决策。** 无法证明归属时先停 C04 和 C07。缺真实模型授权或评测未过，C05 和 C08 只保留界面原型及离线评审。释放的时间优先投向丢失、误判、容量和恢复问题。预算缩减时先保住告警、授权、可信身份和恢复。

## 4. C 组　按证据确定支持范围

[C 组 P0 复盘与发布证据](phase-c-p0.md) 分开记录 C01 进程接管、C02 节点与卷故障、C09 门槛判定和 C03 交付核验。完成实测不代表能力达标。C04–C08 的前置条件保持不变。

[C 组 P1 复核与停用条件](phase-c-p1.md) 对应下表 C04–C08，列出固定提交、回放步骤和后续验收条件。C06 通过的范围限于样例。其余四项已有离线评审记录，尚未开启线上试点。

| 编号 | 方向与议题 | 本轮工作 | 前置 | 人日 | 交付与判据 |
|---|---|---|---|---:|---|
| C01 P0 | 交付 · [manage-service#118](https://github.com/tuxbuddy/manage-service/issues/118) | 验证三副本接管 | B01 | 6 | 隔离环境经负载均衡器切换主副本，按尝试编号逐条对账。列明丢失、重复副作用及接管耗时。 |
| C02 P0 | 交付 · [deploy#28](https://github.com/tuxbuddy/deploy/issues/28) | 实测节点故障与数据恢复 | A10 | 5 | 跨副本核对制品、仓库和附件，再模拟节点失效。独立记录数据库恢复时间、数据损失及限制。 |
| C03 P0 | 交付 · [deploy#57](https://github.com/tuxbuddy/deploy/issues/57) | 核验候选组合的交付条件 | C01、C02、C09 | 3 | 回填可选试点与演练结果。按部署类型复核材料和摘要，记录可发布组合。单节点与高可用分开判断。 |
| C04 P1 | 平台 · [kubuddy-service#150](https://github.com/tuxbuddy/kubuddy-service/issues/150) · [manage-service#162](https://github.com/tuxbuddy/manage-service/issues/162) · [TuxBuddy#47](https://github.com/tuxbuddy/TuxBuddy/issues/47) | 试做受限的只读跳转 | B08 | 4 | 仅在 L2 通过后实现短时引用和双侧复核。验证重建、过期、撤权与停用。无共享凭据。 |
| C05 P1 | 平台 · [manage-service#161](https://github.com/tuxbuddy/manage-service/issues/161) · [TuxBuddy#37](https://github.com/tuxbuddy/TuxBuddy/issues/37) | 试做告警证据与反馈关联 | B04、B09 | 4 | 仅在 L2 通过后绑定告警、诊断尝试、最小证据与反馈。重复提交不重复推理，不提供执行入口。 |
| C06 P1 | 平台 · [manage-plugins#9](https://github.com/tuxbuddy/manage-plugins/issues/9) · [manage-agent#138](https://github.com/tuxbuddy/manage-agent/issues/138) · [manage-service#153](https://github.com/tuxbuddy/manage-service/issues/153) · [manage-frontend#39](https://github.com/tuxbuddy/manage-frontend/issues/39) · [deploy#52](https://github.com/tuxbuddy/deploy/issues/52) · [TuxBuddy#35](https://github.com/tuxbuddy/TuxBuddy/issues/35) | 验证安全事件样例和降级 | B02、B06 | 5 | 确定插件与宿主职责，用样例核对事件 46、默认关闭、去重和审计。保留真实内核测试清单。 |
| C07 P1 | 集成 · [kubuddy-frontend#120](https://github.com/tuxbuddy/kubuddy-frontend/issues/120) · [deploy#34](https://github.com/tuxbuddy/deploy/issues/34) | 验证工作负载到主机证据 | C04 | 5 | 在两集群试点只读跳转及返回。无权、禁用或不唯一时保持原流程，零跨范围展示。 |
| C08 P1 | 集成 · [manage-frontend#41](https://github.com/tuxbuddy/manage-frontend/issues/41) · [TuxBuddy#37](https://github.com/tuxbuddy/TuxBuddy/issues/37) | 试用可核对的 AI 建议 | C05 | 5 | 展示支持、反证、缺失、引用和人工判断。断开模型仍能复测，撤权后旧内容不可见。 |
| C09 P0 | 集成 · [TuxBuddy#36](https://github.com/tuxbuddy/TuxBuddy/issues/36) | 编制发布证据索引 | A03、A10、B03、B06 | 3 | 逐项登记 12 项门槛的版本、环境、证据和缺口，未出结果的项保留未测。C03 汇总最后结果。 |

**阶段决策。** 每种部署形态单独记录“可以承诺、仅限试点、暂缓”的结论。C03 负责核对，不要求所有试点必须上线。发布基础组件时继续执行本身的发布规则。组织级 1.0 须按完整门槛单独评审。

## 5. 发布时需要交付的最少记录

| 记录 | 一行对应什么 | 必需内容 | 归档位置建议 |
|---|---|---|---|
| 稳定版组合 | 一种部署形态的一个正式版本 | 组合号、组件标签与提交、各架构产物摘要、插件清单、Chart、配置版本、许可结论、签名、SBOM | `deploy` 的不可变发行附件，由稳定标签引用 |
| 候选组合 | 一个待验的候选快照 | 新旧差异、支持的升级来源、中间版本、迁移和备份要求、试验开关、失败回退 | `deploy` 的候选清单和 CI 产物 |
| 环境实装 | 一个环境的一次变更 | 实际摘要、架构、数据库和持久卷、参数差异、运行时自报版本、结果和限制 | 部署记录，移除凭据及可识别用户的数据 |
| 诊断复盘 | 一次告警处置尝试 | 发生时间、对象、基线、建议及反证、人工决定、动作耗时、后窗、结论和无法判断的原因 | Manage 审计与授权范围内的报告 |
| 容量与恢复 | 一组固定条件下的运行 | 版本、负载、拓扑、时间区间、原始测量、失败数、队列、RPO 和 RTO、复跑方法 | 对应仓库的测试凭证及 `deploy` 索引 |

### 下一轮组合发布的判定顺序

1. 从已发布标签提取稳定版清单，对比候选。若同一稳定号对应不同版本或不同摘要，拒绝进入稳定版。不要重新打历史标签。当前 `release.yaml` 的消费者先兼容，再分开候选和稳定入口。
2. 明确升级范围。0.4.2 组合与 0.9.0 服务端之间跨越多个组件版本，先读取各版本迁移要求。不能直接升级时公布经验证的分段路径。升级前验证备份可恢复并对比配置严格解码结果。
3. 同一个候选完成新装、旧 Agent 接入、原身份与权限、历史任务可读、新任务写入、告警复测和失败恢复。镜像回退与数据库还原分别记录。对持久卷、插件和旧制品做完整性核对。
4. 不可共享的文件系统必须检查跨副本读写。分别验证制品、仓库发布文件、AI 附件和数据库。仅重启单进程的演练不能支持整节点高可用承诺。
5. 发布入口应显示可支持的安装组合、限制和回退路径。版本升级失败、跨权限可见、误绑定、重复副作用或缺测报恢复时，停止对应能力发布，保留证据和上一可用版本。

### 可以直接使用的验收记录模板

```text
任务编号 / 评审时间 / 负责角色
产品与部署形态 / 组件标签 / 提交 / 产物摘要
前置条件 / 复跑入口 / 测试数据来源 / 预期结果
实际分子与分母 / 耗时 / 异常与遗漏 / 证据链接
回退前提 / 数据损失窗口 / 恢复时间 / 回退后核对
结论与适用范围 / 未决事项 / 再评审条件
```

<a id="repos"></a>

## 6. 按仓查找议题

| 仓库 | 议题与关联任务 |
|---|---|
| [TuxBuddy](https://github.com/tuxbuddy/TuxBuddy/issues) | [#36](https://github.com/tuxbuddy/TuxBuddy/issues/36) A01、A03、C09　·　[#38](https://github.com/tuxbuddy/TuxBuddy/issues/38) A08、B07　·　[#37](https://github.com/tuxbuddy/TuxBuddy/issues/37) B04、C05、C08　·　[#47](https://github.com/tuxbuddy/TuxBuddy/issues/47) B05、C04　·　[#35](https://github.com/tuxbuddy/TuxBuddy/issues/35) B06、C06 |
| [tuxbuddy.github.io](https://github.com/tuxbuddy/tuxbuddy.github.io/issues) | [#4](https://github.com/tuxbuddy/tuxbuddy.github.io/issues/4) A11 |
| [deploy](https://github.com/tuxbuddy/deploy/issues) | [#57](https://github.com/tuxbuddy/deploy/issues/57) A02、A03 打包检查、A10、C03　·　[#52](https://github.com/tuxbuddy/deploy/issues/52) B03、C06　·　[#34](https://github.com/tuxbuddy/deploy/issues/34) B08、C07　·　[#28](https://github.com/tuxbuddy/deploy/issues/28) C02 |
| [manage-service](https://github.com/tuxbuddy/manage-service/issues) | [#159](https://github.com/tuxbuddy/manage-service/issues/159) A07　·　[#118](https://github.com/tuxbuddy/manage-service/issues/118) B01、C01　·　[#160](https://github.com/tuxbuddy/manage-service/issues/160) B06　·　[#162](https://github.com/tuxbuddy/manage-service/issues/162) C04　·　[#161](https://github.com/tuxbuddy/manage-service/issues/161) C05　·　[#153](https://github.com/tuxbuddy/manage-service/issues/153) C06 |
| [manage-agent](https://github.com/tuxbuddy/manage-agent/issues) | [#139](https://github.com/tuxbuddy/manage-agent/issues/139) A06　·　[#127](https://github.com/tuxbuddy/manage-agent/issues/127) B02　·　[#138](https://github.com/tuxbuddy/manage-agent/issues/138) B02、C06 |
| [manage-frontend](https://github.com/tuxbuddy/manage-frontend/issues) | [#40](https://github.com/tuxbuddy/manage-frontend/issues/40) A09、B10　·　[#39](https://github.com/tuxbuddy/manage-frontend/issues/39) C06　·　[#41](https://github.com/tuxbuddy/manage-frontend/issues/41) C08 |
| [manage-plugins](https://github.com/tuxbuddy/manage-plugins/issues) | [#8](https://github.com/tuxbuddy/manage-plugins/issues/8) B03　·　[#9](https://github.com/tuxbuddy/manage-plugins/issues/9) C06 |
| [ai-agent](https://github.com/tuxbuddy/ai-agent/issues) | [#19](https://github.com/tuxbuddy/ai-agent/issues/19) A08 |
| [ai-service](https://github.com/tuxbuddy/ai-service/issues) | [官网 #4](https://github.com/tuxbuddy/tuxbuddy.github.io/issues/4) A11 [构建修复](https://github.com/tuxbuddy/ai-service/pull/51)　·　[#50](https://github.com/tuxbuddy/ai-service/issues/50) B04　·　[#20](https://github.com/tuxbuddy/ai-service/issues/20) B09 |
| [ark](https://github.com/tuxbuddy/ark/issues) | [#5](https://github.com/tuxbuddy/ark/issues/5) A08、B07 |
| [kubuddy-frontend](https://github.com/tuxbuddy/kubuddy-frontend/issues) | [#119](https://github.com/tuxbuddy/kubuddy-frontend/issues/119) A05　·　[#62](https://github.com/tuxbuddy/kubuddy-frontend/issues/62) 关联工具链，独立验收　·　[#120](https://github.com/tuxbuddy/kubuddy-frontend/issues/120) C07 |
| [kubuddy-service](https://github.com/tuxbuddy/kubuddy-service/issues) | [#149](https://github.com/tuxbuddy/kubuddy-service/issues/149) A04　·　[#150](https://github.com/tuxbuddy/kubuddy-service/issues/150) B05、C04 |
| [kubuddy-sdk](https://github.com/tuxbuddy/kubuddy-sdk/issues) | [#21](https://github.com/tuxbuddy/kubuddy-sdk/issues/21) A04、B08 |
| [kubuddy](https://github.com/tuxbuddy/kubuddy) | [官网 #4](https://github.com/tuxbuddy/tuxbuddy.github.io/issues/4) A11，由 [kubuddy#15](https://github.com/tuxbuddy/kubuddy/pull/15) 补齐集群文档 |

同一议题内的多个检查点可分别回填，例如 [deploy#57](https://github.com/tuxbuddy/deploy/issues/57) 的 A02 验收后，A06 和 A07 即可开始。跨仓任务先在各自议题登记证据，再将结论回链 [TuxBuddy#36](https://github.com/tuxbuddy/TuxBuddy/issues/36)。A05 关联的 [kubuddy-frontend#62](https://github.com/tuxbuddy/kubuddy-frontend/issues/62) 沿原工具链计划推进。C06 的样例验收不会关闭安全二期的整体验收。
