# 代码、发行与验收证据

[整体规划](README.md)　·　[设计草案](contracts.md)　·　[执行任务](execution.md)

> **后续验收**　[第一阶段 P0 实测](p0-results.md) 补充了稳定与候选清单、双空库安装、权限修复、回切、告警复测和官网复验。三个组件仓恢复 kubuddy-service、kubuddy-frontend、kubuddy-sdk 名称，文档站 kubuddy 参与 A11。下文保留当时的仓名、模块路径和测试范围。服务端 0.5.5、控制台 0.5.3 和 Go SDK 0.9.0 的原标签现已无法解析，相关链接改指当时的源码提交。回切必须预先保留原实例与制品。

> **第二阶段补测**　[四项 P0 结果](phase-b-p0.md) 补充门槛 1、2、3、4、7、8 和 10 的实测、反例与未测项。以下是原始基线，当前结论请结合后续报告阅读。

> **第二阶段 P1**　[五项结果和一项待复测](phase-b-p1.md) 补充门槛 2、5、6、9 和 12 的证据。双集群、模拟内核环境、合成观测的本地模型实测各有独立分母。

> **第三阶段 P0**　[12 项门槛的首轮复盘](phase-c-p0.md) 与[分子分母和未测原因](release-evidence.json) 对应下文第 3 节。原基线保留，用固定提交查后续证据。

**基线时间为 2026-12-27 12:42 UTC。** 以[组织仓库列表](https://github.com/orgs/tuxbuddy/repositories)和 GitHub API 核对公开仓的默认分支、发布、标签和议题。排除 Rust 项目后，13 个仓库在写入本计划前共有 14 个开放议题和 6 个开放 PR。下表保留当时数据以便复查。最新进展见[执行清单](execution.md)中的议题。

> **同日发布补记（13:21 UTC）**　12:50 发布了 [KuBuddy 控制台 0.6.0](https://github.com/tuxbuddy/kubuddy-frontend/commit/5512871d2a237b596102b2de529b1363c7bd40fc)。官方 ZIP 共 4,077,706 字节，校验和一致，605 项均可读取，含根目录 `index.html`。13:01 [服务端 #148](https://github.com/tuxbuddy/kubuddy-service/pull/148) 修复合入，13:16 [服务端 0.6.0](https://github.com/tuxbuddy/kubuddy-service/commit/7d433dcaae4d9e38ef5b6fb74024f7cfa4870b96) 正式发布，标签指向 `7d433dc`。此时 Go SDK 最新正式发布仍为 go/v0.9.0。下文的服务端测试针对快照提交。新库首次登录、空时间语义、同版实装与回切需按 [kubuddy-service#149](https://github.com/tuxbuddy/kubuddy-service/issues/149)、[kubuddy-frontend#119](https://github.com/tuxbuddy/kubuddy-frontend/issues/119) 验证，[kubuddy-sdk#21](https://github.com/tuxbuddy/kubuddy-sdk/issues/21) 另验 Go 模块。

阅读口径有四种。**已发布**指有正式 GitHub Release 或注明的独立组件标签。**主分支**指当时的实现。**环境记录**来自项目维护者的历史部署或演练。**本次复核**是本机隔离副本中的检查与测试。四类结果不可互相替代。下表的仓库名固定到提交，议题链接会显示后续更新。

## 1. 13 仓快照

| 仓库 | 主分支 | 最新正式发布 | 开放议题 / PR | 对规划有影响的差异 |
|---|---|---|---:|---|
| [TuxBuddy](https://github.com/tuxbuddy/TuxBuddy/tree/5bf845532ad2261755c21a693d9c5b3543547b27) | `5bf84553` | 未见 | 4 / 0 | 治理记录仍为 11 活跃仓。更新地图与边界需 L3 决策。 |
| [tuxbuddy.github.io](https://github.com/tuxbuddy/tuxbuddy.github.io/tree/4943289d1a0531c335aeae3da082bdf2d1aaf252) | `4943289d` | 未见 | 0 / 0 | 应用入口按主机、AI 与资产组织。KuBuddy 导流和成熟度标注待补。 |
| [manage-service](https://github.com/tuxbuddy/manage-service/tree/5955289c521a869737aef60075b13b90aabf45c6) | `5955289c` | [v0.9.0](https://github.com/tuxbuddy/manage-service/releases/tag/v0.9.0) | 2 / 1 | 服务端版与 sdk/v0.2.0 独立。主分支另有原始样本清理调整。 |
| [manage-agent](https://github.com/tuxbuddy/manage-agent/tree/3fd5fa4e7f36489c665470d687939839525467a5) | `3fd5fa4e` | [v0.6.0](https://github.com/tuxbuddy/manage-agent/releases/tag/v0.6.0) | 2 / 0 | 旧标签直接编译仓内插件，当前 Makefile 钉住插件仓 v0.2.0。 |
| [manage-plugins](https://github.com/tuxbuddy/manage-plugins/tree/9723a7b6ca898a82c0f9aac8848cd650aeb8eefa) | `9723a7b6` | [v0.2.0](https://github.com/tuxbuddy/manage-plugins/releases/tag/v0.2.0) | 0 / 0 | 单独的根标签与各 Go 子模块标签并存，不能按一个版本替换。 |
| [manage-frontend](https://github.com/tuxbuddy/manage-frontend/tree/99c951d6c068e388a7eafb9336bf51cceeea4e27) | `99c951d6` | [v0.7.0](https://github.com/tuxbuddy/manage-frontend/releases/tag/v0.7.0) | 1 / 0 | 与服务端 0.9.0 有配对记录。模块化导航和复测详情已实现。 |
| [ark](https://github.com/tuxbuddy/ark/tree/b46690fe7ed868d5b0d84c9f6569da1df84d9f42) | `b46690fe` | 未见 | 0 / 0 | VERSION 0.3.0。已依赖 Manage SDK 0.2.0，需区分源码版本和发布物。 |
| [ai-service](https://github.com/tuxbuddy/ai-service/tree/11e320e61cd313979e97bf9da2abbd93ff0f00b7) | `11e320e6` | [v0.3.0](https://github.com/tuxbuddy/ai-service/releases/tag/v0.3.0) | 1 / 0 | 正式标签含 10 个故障文件，主分支已扩成 30 个文件。README 限制分发。 |
| [ai-agent](https://github.com/tuxbuddy/ai-agent/tree/bdc3e21b882f7dcca85514f4b35817fc71527dcd) | `bdc3e21b` | [v2.2.0](https://github.com/tuxbuddy/ai-agent/releases/tag/v2.2.0) | 0 / 0 | 主干引入 Manage SDK 0.2.0 与个人会话。2.2.0 标签无该 SDK 依赖。 |
| [kubuddy-frontend](https://github.com/tuxbuddy/kubuddy-frontend/tree/5512871d2a237b596102b2de529b1363c7bd40fc) | `5512871d` | [v0.5.3](https://github.com/tuxbuddy/kubuddy-frontend/tree/486726019f40ff143c547e31807beddb64cf1b28) | 1 / 1 | 主分支已统一到 0.6.0，需配套同版服务端。控制台 0.6.0 后续发布见顶部补记。 |
| [kubuddy-service](https://github.com/tuxbuddy/kubuddy-service/tree/6459fe177c45d09d40652d82c8c74e4177e5ba1b) | `6459fe17` | [v0.5.5](https://github.com/tuxbuddy/kubuddy-service/tree/d2a8f178331be0d94b3f63ad3aacb6561c71c1b4) | 0 / 2 | 0.5.5 支持按项查询。主分支已合入 0.6.0 的独立安装与新接口。后续发布见顶部补记。 |
| [kubuddy-sdk](https://github.com/tuxbuddy/kubuddy-sdk/tree/a0ea9886f14705e0a98a2d6127b101b45c9b718f) | `a0ea9886` | [go/v0.9.0](https://github.com/tuxbuddy/kubuddy-sdk/tree/4a536a1eccee65416d2ed9034261ade4f7b7df49/go) | 0 / 2 | 主分支的 Go 0.10.0 更改模块路径与观察授权。按 0.9.0 与 0.10.0 分开验证。 |
| [deploy](https://github.com/tuxbuddy/deploy/tree/744ee28e35e39a1cab955609bb5b703f7e6b5119) | `744ee28e` | [release-v0.4.2](https://github.com/tuxbuddy/deploy/releases/tag/release-v0.4.2) | 3 / 0 | 主分支登记了新组件，最新正式组合仍为 0.4.2。Manage Chart 0.8.0 另计。 |

### 最重要的四组差异

**组合号与组件。** [历史标签清单](https://github.com/tuxbuddy/deploy/blob/e45eb76b3685fcae51302e48db426e48d9cb42a9/release.yaml) 和 [本次主分支清单](https://github.com/tuxbuddy/deploy/blob/744ee28e35e39a1cab955609bb5b703f7e6b5119/release.yaml) 的 `release` 字段都是 0.4.2，但组件集合不同。两套清单由不同提交产生。这里的差异指向版本沟通和可复现性风险，没有证据表明历史附件被替换。

| 项目 | 12 月 23 日正式组合标签 | 12 月 27 日主分支 | 需要复核 |
|---|---|---|---|
| manage-service | 0.4.2 | 0.9.0 | 确认中间版本的数据库与配置迁移，验证升级和恢复 |
| manage-frontend | 0.6.0 | 0.7.0 | 以实际后端版本回放，保留旧静态资源摘要 |
| manage-agent | 0.6.0 | 0.6.0 | 主分支版本标识没有表达插件拆分后的全部差异 |
| manage-plugins | 无独立记录 | 0.2.0 | 先判定宿主的构建来源，不能给原 0.6.0 包补写不存在的依赖 |
| ai-service / ai-agent | 0.3.0 / 2.2.0 | 0.3.0 / 2.2.0 | 将主分支的评测扩量和个人会话与发布包分开记录 |
| Manage Helm Chart | 0.8.0 | 0.8.0 | 模板版本与镜像摘要分别确认。镜像的滚动标签不能作为唯一回退定位 |

[控制面 0.9.0](https://github.com/tuxbuddy/manage-service/releases/tag/v0.9.0) 和 [前端 0.7.0](https://github.com/tuxbuddy/manage-frontend/releases/tag/v0.7.0) 都有组件发布。[环境记录](https://github.com/tuxbuddy/deploy/blob/744ee28e35e39a1cab955609bb5b703f7e6b5119/docs/43-deploy-log.md) 将两套环境的升级与隔离回放分开。隔离回放 9 轮、每轮 502 条规则，验证了同容器复测、缺测、人工关闭和规则覆盖。现场没有启用的业务规则，不能把回放当作真实业务恢复率。

**Agent 与插件。** [旧版构建](https://github.com/tuxbuddy/manage-agent/blob/v0.6.0/Makefile) 直接调用 `plugins/` 下的脚本。[现有构建](https://github.com/tuxbuddy/manage-agent/blob/3fd5fa4e7f36489c665470d687939839525467a5/Makefile) 固定根标签，[go.mod](https://github.com/tuxbuddy/manage-agent/blob/3fd5fa4e7f36489c665470d687939839525467a5/go.mod) 中 `bpfevent`、`policy`、`sdk` 各为 0.1.0，`protocol` 为 0.2.0。应同时记录宿主构建提交、插件仓根标签、子模块、启用清单、分架构产物和配置兼容。不能拿控制面 0.7.0 与滚动 Agent 的一组验证代替 0.9.0 对所有节点版本的证明。

**SDK 消费端。** [Manage SDK](https://github.com/tuxbuddy/manage-service/blob/5955289c521a869737aef60075b13b90aabf45c6/sdk/README.md) 的只读预检和项目权限有独立版本。Ark 与 AI 终端已在主分支消费 0.2.0。AI 服务还有自己的 [ManagerClient](https://github.com/tuxbuddy/ai-service/blob/11e320e61cd313979e97bf9da2abbd93ff0f00b7/internal/app/tools/manager.go)，不要推断所有调用都已经迁移。[deploy#55](https://github.com/tuxbuddy/deploy/pull/55) 于核对期间合并，已重新读取变更，包含个人会话终端和 Ark 项目只读凭据示例。[发行说明](https://github.com/tuxbuddy/deploy/blob/744ee28e35e39a1cab955609bb5b703f7e6b5119/docs/release.md) 明确区分试验镜像与正式组件。这也说明终端的个人查询、服务账号的自动同步和模型的用户委托要分别验证。

**KuBuddy 版本与来源。** [前端应用版本](https://github.com/tuxbuddy/kubuddy-frontend/blob/5512871d2a237b596102b2de529b1363c7bd40fc/apps/web-ele/package.json)、[已发静态版本](https://github.com/tuxbuddy/kubuddy-frontend/tree/486726019f40ff143c547e31807beddb64cf1b28)、[服务端 0.5.5 的观察接口](https://github.com/tuxbuddy/kubuddy-service/blob/d2a8f178331be0d94b3f63ad3aacb6561c71c1b4/biz/rpc/observer.go) 和 [0.9.0 Go SDK 能力](https://github.com/tuxbuddy/kubuddy-sdk/blob/4a536a1eccee65416d2ed9034261ade4f7b7df49/go/CHANGELOG.md) 应逐项配对。服务端 [聚合实现](https://github.com/tuxbuddy/kubuddy-service/commit/90cbe5d44a67393d8cb45ec9046e5d65f9acd531) 在 v0.5.5 标签之后。同一接口世代的混合副本应以共同支持的能力为限。0.5 系列与 0.6.0 存在不兼容变更，不能混用后端或仅替换页面。

**旧版与新主分支的差别。** 切换前的[服务端](https://github.com/tuxbuddy/kubuddy-service/blob/c4e425fed091f59a80e0c47ebec88e546649685e/go.mod)和 [SDK](https://github.com/tuxbuddy/kubuddy-sdk/blob/4a536a1eccee65416d2ed9034261ade4f7b7df49/go/go.mod) 仍使用原组织的 Go 模块路径。新[服务端模块](https://github.com/tuxbuddy/kubuddy-service/blob/6459fe177c45d09d40652d82c8c74e4177e5ba1b/go.mod)及[SDK 模块](https://github.com/tuxbuddy/kubuddy-sdk/blob/a0ea9886f14705e0a98a2d6127b101b45c9b718f/go/go.mod) 已切换到 `github.com/tuxbuddy/`，服务端仍有独立的 Helm 模块替换。旧消费方应保留锁定的构建，新消费方应核实导入路径、标签、依赖解析和版本注入。Git 仓库重定向不能证明 Pages 站点已迁移。[Go 模块规范](https://go.dev/ref/mod#module-path) · [GitHub 迁移说明](https://docs.github.com/en/repositories/creating-and-managing-repositories/transferring-a-repository)

**KuBuddy 0.6.0 切换的增量核对。** 12:29、12:36 和 12:40 UTC 依次合并了[控制台 #118](https://github.com/tuxbuddy/kubuddy-frontend/pull/118)、[服务端 #147](https://github.com/tuxbuddy/kubuddy-service/pull/147)和[SDK #19](https://github.com/tuxbuddy/kubuddy-sdk/pull/19)。[控制台记录](https://github.com/tuxbuddy/kubuddy-frontend/blob/5512871d2a237b596102b2de529b1363c7bd40fc/CHANGELOG.md)与[服务端说明](https://github.com/tuxbuddy/kubuddy-service/blob/6459fe177c45d09d40652d82c8c74e4177e5ba1b/README.md)要求同版 0.6.0，使用独立空 MySQL 或 PostgreSQL 库并重新登记集群和授权。[Go 变更记录](https://github.com/tuxbuddy/kubuddy-sdk/blob/a0ea9886f14705e0a98a2d6127b101b45c9b718f/go/CHANGELOG.md)要求消费方改用 `github.com/tuxbuddy/kubuddy-sdk/go@v0.10.0`，重签观察授权，清单查询由 `ListDeployments` 改为 `ListDeploymentSummaries`。截至 12:42 UTC，三仓最新正式发布仍分别为 0.5.3、0.5.5 和 go/v0.9.0。文档版本、Git 标签、正式制品和安装结果分开记录。[新旧切换验收](execution.md)

**用户入口实测。** 12:32 UTC 对 5 个公开页面发起 GET 请求。[官网](https://tuxbuddy.github.io/)、[部署站](https://tuxbuddy.github.io/deploy/)、[快速开始](https://tuxbuddy.github.io/deploy/guide/quickstart.html)、[首次诊断](https://tuxbuddy.github.io/deploy/user-guide/first-diagnosis.html) 均返回 200 且页面标题匹配。[新版 KuBuddy README](https://github.com/tuxbuddy/kubuddy-frontend/blob/5512871d2a237b596102b2de529b1363c7bd40fc/README.md) 指向的 `https://tuxbuddy.github.io/kubuddy/` 在 12:32 UTC 和 12:54 UTC 复核均返回 404，页面标题为“找不到页面 · TuxBuddy”。复核时应确认最终地址、标题与安装版本，不能只看 HTTP 状态。 后续在 [tuxbuddy.github.io#4](https://github.com/tuxbuddy/tuxbuddy.github.io/issues/4) 跟踪。

**无 AI 试用的起点。** 在独立副本使用占位配置和 Docker Compose 5.7.0 的 `config --services` 检查解析结果。[默认 Compose](https://github.com/tuxbuddy/deploy/blob/744ee28e35e39a1cab955609bb5b703f7e6b5119/docker/compose.yaml) 含控制面、控制台、AI 服务，本机 Agent 在另一个配置组。旧代理路径还引用 [AI 上游](https://github.com/tuxbuddy/deploy/blob/744ee28e35e39a1cab955609bb5b703f7e6b5119/nginx/manage-console.conf#L134-L135)。[单机面板](https://github.com/tuxbuddy/deploy/blob/744ee28e35e39a1cab955609bb5b703f7e6b5119/docker/compose.panel.yaml) 含控制面、控制台、本机 Agent，使用单独的代理配置。两套文件都需要在发行时核对实际镜像，单机面板默认共用一个标签，三个组件的版本号却不同。建议用明确的镜像摘要清单逐项锁定，并验证无 AI 启动、登录、诊断和退出。配置解析未启动任何业务服务。

## 2. 发布范围与授权

13 仓的根文件中，Manage 四仓、Deploy 和 AI 终端有 GPL 许可文件，组织与官网有 Apache-2.0，KuBuddy 前端及 SDK 有 MIT。其余三个仓的根目录未见 LICENSE。此处仅记录项目公开材料与待确认范围，不能据此推断已获授权或判定违规。

| 待核对仓库 | 当前材料 | 建议决策 |
|---|---|---|
| ai-service | [README 的许可声明](https://github.com/tuxbuddy/ai-service/blob/11e320e61cd313979e97bf9da2abbd93ff0f00b7/README.md) 限制未经授权的分发。[组织许可审计](https://github.com/tuxbuddy/TuxBuddy/blob/5bf845532ad2261755c21a693d9c5b3543547b27/docs/LICENSE-AUDIT.md) 仍列为待定 | 核对既有发布、镜像、二次分发和文档允许范围，取得权利人决定前将新增组合分发单列审查 |
| ark | [仓库快照](https://github.com/tuxbuddy/ark/tree/b46690fe7ed868d5b0d84c9f6569da1df84d9f42) 可见源码与版本文件，未见根 LICENSE 或正式 Release | 明确允许使用的源代码与二进制范围，补版本、升级、数据库迁移与回退说明 |
| kubuddy-service | [旧版说明](https://github.com/tuxbuddy/kubuddy-service/blob/c4e425fed091f59a80e0c47ebec88e546649685e/README.md)记录参考来源及接口生成过程。[新主分支](https://github.com/tuxbuddy/kubuddy-service/tree/6459fe177c45d09d40652d82c8c74e4177e5ba1b)根目录仍未见 LICENSE | 记录接口定义、工具生成物、数据库定义、参考来源及实际分发物的来源和授权，由权利人或合规人员复核 |

GitHub 对仓库可见性和许可证分别说明。公开页面只能证明材料可见。建议分发审核逐项登记组件、版本、来源、授权依据、允许的交付形式、所需声明和确认人。未决部分不阻塞其他可独立交付的部分。[GitHub 许可证说明](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository) 原审计见 [TuxBuddy#2](https://github.com/tuxbuddy/TuxBuddy/issues/2)，本次三组交付范围由 [A03](https://github.com/tuxbuddy/TuxBuddy/issues/36) 逐项登记。

## 3. 1.0 的 12 项门槛

沿用 [组织年度路线图](https://github.com/tuxbuddy/TuxBuddy/blob/5bf845532ad2261755c21a693d9c5b3543547b27/docs/ROADMAP.md) 原门槛，补充责任与复核动作。当前没有把任何单仓测试换算成组织 1.0 已通过。涉及范围外实现的项目仍由原维护者另行确认，这里只核对本次涉及的部分。

| 序号与主题 | 正式目标摘要 | 已有证据与局限 | 主责与下一步 |
|---|---|---|---|
| 01　千节点容量 | 1,000 节点，60 秒心跳。API P99 < 500 ms，无消息积压告警。 | Linux、MySQL、双副本 90 秒，六类最慢 P99 为 18.8 ms。心跳周期与正式要求不同，缺队列水位。 | [manage-service](https://github.com/tuxbuddy/manage-service/issues/118) · [B01](https://github.com/tuxbuddy/manage-service/issues/118)。按正式频率至少稳态 30 分钟。分开成功、超时与限流，核对队列和审计。 |
| 02　多集群观测 | 至少 10 个真实或仿真集群，只读追溯到内核证据。 | 有节点采集和容器关联用例。尚无同一候选组合的 10 集群结果。 | [deploy](https://github.com/tuxbuddy/deploy/issues/34) · [B08](https://github.com/tuxbuddy/deploy/issues/34)。先测两集群同名、重建、迟到、短生命周期，再扩至十集群。误归属为零。 |
| 03　三副本接管 | 三副本切换中在途任务零丢失、零重复副作用。 | 双副本有调度租约接管记录，未覆盖三副本和负载均衡客户端。 | [manage-service](https://github.com/tuxbuddy/manage-service/issues/118) · [C01](https://github.com/tuxbuddy/manage-service/issues/118)。逐条回放尝试与隔离令牌，测客户端中断时长。整节点故障另验。 |
| 04　节点开销 | 常驻 RSS ≤ 50 MiB，单核 CPU 五分钟均值 ≤ 1%。 | 7 台中 6 台有约 25 小时有效容器样本。滚动版本，仍缺活跃中继与压力结果。 | [manage-agent](https://github.com/tuxbuddy/manage-agent/issues/127) · [B02](https://github.com/tuxbuddy/manage-agent/issues/127)。测完整常驻进程树、内核开销、积压、重启和恢复。额外扫描单列。 |
| 05　遥测正确性 | 真实内核复跑 10 项，包含块 IO、主缺页和中断配对。 | 已有十项正确性台账。用例存在不能代替同版本真实内核结果。 | [manage-plugins](https://github.com/tuxbuddy/TuxBuddy/blob/5bf845532ad2261755c21a693d9c5b3543547b27/docs/correctness-ledger.md) · [B03](https://github.com/tuxbuddy/manage-plugins/issues/8)。逐项记录真机、仿真、降级与缺项。无法在本次范围验证的项保留未测。 |
| 06　内核与架构兼容 | AMD64 与 ARM64 覆盖主流及国产 Linux，降级语义一致。 | 部署仓含 Debian、Ubuntu 的四个测试档，尚需补齐目标发行版证据。 | [deploy](https://github.com/tuxbuddy/deploy/blob/744ee28e35e39a1cab955609bb5b703f7e6b5119/scripts/ci/kernel-matrix-tiers.yaml) · [B03](https://github.com/tuxbuddy/deploy/issues/52)。按内核、架构、发行版、探针列通过与受限范围，补 RHEL 系与国产档。 |
| 07　任务可靠性 | 断链、超时、切换后能对账，未出现重复执行或残留探针。 | 任务文档、对账用例与单组件测试已有。完整故障链仍需同组合复跑。 | [manage-service](https://github.com/tuxbuddy/manage-service/blob/5955289c521a869737aef60075b13b90aabf45c6/docs/TASK_DOMAIN.md) · [C01](https://github.com/tuxbuddy/manage-service/issues/118)。逐个核对在途、未知、迟到、卸载及最终状态，确认无孤儿执行。 |
| 08　审批与审计 | 所有需审批的高危动作均有有效凭证和可回放审计。 | 诊断有一次性审批凭证。当前证据不能代表命令、制品、补丁等全部动作。 | [manage-service](https://github.com/tuxbuddy/manage-service/blob/5955289c521a869737aef60075b13b90aabf45c6/internal/app/approval/approval.go) · [B06](https://github.com/tuxbuddy/manage-service/issues/160)。按路由和实际动作建立分母。抽查操作者、目标、参数、凭证、结果与拒绝。 |
| 09　故障集与实战 | 至少 30 类机制，并列出端到端各环节的实际通过比例。 | 主干有 50 个离线样本、30 类机制。真实流程未形成同等覆盖记录。 | [ai-service](https://github.com/tuxbuddy/ai-service/blob/11e320e61cd313979e97bf9da2abbd93ff0f00b7/docs/eval-coverage.md) · [B09](https://github.com/tuxbuddy/ai-service/issues/20)。先做 CPU 节流、OOM、写延迟。按故障编号逐阶段记录实测和缺口。 |
| 10　发布安全核查 | 发布校验全绿。高危越权、重放、参数变更均被拒绝并留痕，P0 清零。 | 有发布校验、权限与节点策略测试，仍需核对同一候选的全量结果和未决项。 | [TuxBuddy](https://github.com/tuxbuddy/TuxBuddy/blob/5bf845532ad2261755c21a693d9c5b3543547b27/docs/SECURITY.md) · [C03](https://github.com/tuxbuddy/deploy/issues/57)。逐条复核安全清单及权限负例，检查发布附件、来源和回退。 |
| 11　备份与容灾 | 数据丢失窗口不超过一个备份周期，恢复时间有实测。 | 旧版 SQLite 升级演练记录回退 25 秒。无法据此承诺集群节点故障恢复。 | [deploy](https://github.com/tuxbuddy/deploy/issues/28) · [C02](https://github.com/tuxbuddy/deploy/issues/28)。在目标数据库和存储上演练备份恢复，验证制品、附件、历史任务和数据损失。 |
| 12　AI 质量 | 实测根因命中阈值经评审，结论可追溯率与高危审批覆盖率均为 100%。 | 离线回放有基线。尚缺真实模型、有效人工复核及高危动作样本的完整报告。 | [ai-service](https://github.com/tuxbuddy/ai-service/issues/20) · [B09](https://github.com/tuxbuddy/ai-service/issues/20)。记录模型和提示版本。分列误报、拒答、引用与审批，无分母标为未测。 |

**为什么要区分三种可靠性。** [千节点复跑](https://github.com/tuxbuddy/manage-service/issues/118#issuecomment-8051978949)验证了一次短测和调度租约转移。[节点开销补测](https://github.com/tuxbuddy/manage-agent/issues/127#issuecomment-8109064703)说明容器 Agent 的长稳样本已有积累。[节点故障域改造](https://github.com/tuxbuddy/deploy/issues/28#issuecomment-8043792069)说明副本分散之后独立卷的制品、发布目录、AI 附件和本地数据库仍有恢复约束。后续评审分别报告进程接管、整节点失效和数据库恢复。旧的 [升级演练](https://github.com/tuxbuddy/deploy/blob/744ee28e35e39a1cab955609bb5b703f7e6b5119/docs/upgrade-drill.md) 由 0.6.0 到 0.7.0-drill，不能拿 25 秒回退时间承诺新组合。

## 4. 写入计划前的开放议题

以下 14 张议题均继续使用原编号。当前任务只覆盖需要补齐的证据，原单的长期验收条件保留。新增与复用的议题见[按仓索引](execution.md#repos)。

| 已有议题 | 应如何处置 | 当前任务 |
|---|---|---|
| [TuxBuddy#36](https://github.com/tuxbuddy/TuxBuddy/issues/36) | 作为 2027 年度提案母单。回填已完成的五项，跟踪产品边界、分发依据与证据索引 | A01、A03、C09 |
| [TuxBuddy#37](https://github.com/tuxbuddy/TuxBuddy/issues/37) | 评审单告警 AI 建议和复测关联，决定是否启用受限试点 | B04、C05、C08 |
| [TuxBuddy#38](https://github.com/tuxbuddy/TuxBuddy/issues/38) | 归属接口评审。浏览器撤回已[补验](https://github.com/tuxbuddy/TuxBuddy/issues/38#issuecomment-7903816427)，继续核验授权变化、可选接入和剩余限制 | A08、B07 |
| [TuxBuddy#35](https://github.com/tuxbuddy/TuxBuddy/issues/35) | 主机安全按分期继续。已完成基线的历史演练，运行时检测和边界防护分开排 | B06、C06 |
| [manage-agent#138](https://github.com/tuxbuddy/manage-agent/issues/138) | 保留宿主生命周期、能力与开关的跟踪。将实际插件代码责任明确给拆出的 manage-plugins | B02、C06 |
| [manage-service#153](https://github.com/tuxbuddy/manage-service/issues/153) | 安全事件类型 46、台账与高等级告警去重。先审契约和样例再排正式摄入 | C06，后续实现 |
| [manage-frontend#39](https://github.com/tuxbuddy/manage-frontend/issues/39) | 保留独立安全事件页和告警相互跳转。首季先验事件字段和停用状态 | C06，次季排页面 |
| [deploy#52](https://github.com/tuxbuddy/deploy/issues/52) | 继承双层默认关闭和真实内核验证要求，明确各档可用性与降级原因 | B03、C06 |
| [deploy#34](https://github.com/tuxbuddy/deploy/issues/34) | 先用两个集群量化同名、重建、短生命周期、延迟到达与错误关联，再扩展至十个 | B08、C07 |
| [manage-service#118](https://github.com/tuxbuddy/manage-service/issues/118) | 承接 Linux 短测，补全稳态负载、队列、三副本和客户端切换 | B01、C01 |
| [manage-agent#127](https://github.com/tuxbuddy/manage-agent/issues/127) | 使用已有长稳证据，补中继、积压、重启和整组测量 | B02 |
| [deploy#28](https://github.com/tuxbuddy/deploy/issues/28) | 清单已有缓解，继续验证共享数据、节点失效和恢复。不与进程切换混算 | C02 |
| [ai-service#20](https://github.com/tuxbuddy/ai-service/issues/20) | 样本扩量已完成，优先实测真实模型和逐阶段故障演练 | B09 |
| [kubuddy-frontend#62](https://github.com/tuxbuddy/kubuddy-frontend/issues/62) | 工具链主版本按上游兼容条件独立回归。避免与组织迁移和 Web 发布修正混在一起 | A05 |

**快照时的 6 个开放 PR。** [manage-service#154](https://github.com/tuxbuddy/manage-service/pull/154) 涉及 OIDC 协议实现切换。现有登录与退出能力和这次 SDK 替换分开验收。需要覆盖原有身份绑定、会话撤销、TLS、回调和回退。依赖更新 [kubuddy-frontend#117](https://github.com/tuxbuddy/kubuddy-frontend/pull/117)、[kubuddy-service#145](https://github.com/tuxbuddy/kubuddy-service/pull/145)、[kubuddy-service#146](https://github.com/tuxbuddy/kubuddy-service/pull/146)、[kubuddy-sdk#17](https://github.com/tuxbuddy/kubuddy-sdk/pull/17)、[kubuddy-sdk#18](https://github.com/tuxbuddy/kubuddy-sdk/pull/18) 作为独立维护批次，先跑同一套服务端与 SDK 兼容用例。数量只用于核对范围。

**已经关闭的五项。** [manage-service#117](https://github.com/tuxbuddy/manage-service/issues/117) 修正复测窗口，[manage-frontend#29](https://github.com/tuxbuddy/manage-frontend/issues/29) 关联诊断与前后对比，[ai-service#19](https://github.com/tuxbuddy/ai-service/issues/19) 校正评分，[deploy#32](https://github.com/tuxbuddy/deploy/issues/32) 交付一次升级演练，[deploy#33](https://github.com/tuxbuddy/deploy/issues/33) 交付首次诊断演示。新计划把它们作为已有基础和回归入口。

## 5. 基线复核方法和结果

使用上表固定提交的独立源码副本，避免把本地尚未合并的工作当成项目现状。测试运行在 macOS arm64，Go 使用 1.27.4 或仓库选择的 1.27.5，关闭 Go 工作区与远程依赖下载。Manage 前端采用既有依赖。先用本机 Node.js 26.10.0 抽查，再用仓库声明支持的 24.24.0 重跑相同的 6 个文件。两轮均通过，按第二轮去重计数。

| 验证面 | 本次结果 | 覆盖范围 |
|---|---:|---|
| Manage 控制面 | 104 个顶层 Go 测试通过 | alert 74、verify 21、k8s 4、approval 5 |
| Manage SDK | 6 个通过 | `sdk/inventory` |
| Manage 节点端与策略 | 33 个通过 | k8sreport 8、reconcile 12、插件 policy 13 |
| Ark | 11 个通过 | `internal/cmdb`。首轮跳过 2 个数据库用例，随后在一次性 MySQL 8.4.13 的两个空库重跑，全过并移除临时容器 |
| AI 服务和终端 | 33 个通过 | 诊断评测包 22，终端主机清单、会话和范围相关选测 11 |
| KuBuddy 服务与 SDK | 47 个通过 | 服务端工作负载树与观察范围选测 8，Go SDK 新模块路径下的 `go/rpc` 39 |
| Manage 前端 | 6 个文件，52 个测试通过 | 导航、告警信号、规则输入、诊断与复测组件及复测引用 |
| Deploy 工具 | 8 个 Python 测试通过 | 个人终端模板、运行时、集群标识、漂移、任务生命周期、读取失败和清理均为离线测试 |
| AI 离线回放 | 50/50，30 类 | `diageval -mode=fake` 重建的覆盖矩阵与仓库文件逐字节一致，不计入真实模型效果 |
| KuBuddy 契约 | 通过 | 184 条路由、41 个 MCP 工具、17 份夹具和 OpenAPI 错误响应的一致性，不代表每条接口均已在线验证 |
| KuBuddy 控制台 | 两个脚本通过 | 39 个工作区版本一致，185 处 API 引用通过分组检查。独立源码副本未做 Git 标签核对。引用数不代表接口数 |
| 公开入口与单机选型 | 4 个页面可达，1 个返回 404。两份配置解析通过 | 见第 1 节。未进行正式包安装或业务部署 |
| KuBuddy 前端正式包 | SHA-256 与 ZIP 完整性均通过 | 对 `kubuddy-frontend-v0.6.0.zip` 核验声明的文件摘要，未连接实际集群 |
| 组合清单 | 5 项通过，1 项按范围跳过 | 现有脚本核对 4 个组件的版本文件及 Chart。另手工对照历史标签，发现同一组合号在主分支与已发版本间存在差异 |

主分支合计 **234 个不重复的 Go 顶层测试、52 个前端测试、8 个 Python 测试通过**。Go 只计最终通过的独立顶层用例。不同类型检查分别统计。未在生产环境执行部署、压力测试或故障注入，未向外部模型发送数据。本报告未验证全部 CI 工作流或所有部署组合。AI 终端主分支在快照时的一次 [Actions 运行](https://github.com/tuxbuddy/ai-agent/actions/runs/52073558182) 含取消的 macOS 作业，正式发版前应补齐对应证据，本地选测不替代它。

**核对期间合入的版本。** [deploy#56](https://github.com/tuxbuddy/deploy/pull/56) 补充个人终端短时读取重试。合入后重跑全部 8 个离线用例，覆盖原先 6 个，未重复相加。合并前测试的 [KuBuddy 服务端提交](https://github.com/tuxbuddy/kubuddy-service/tree/6928e71498b8950e5c1b814e64732c1ab312bbe9) 与上表合并提交的 Git 目录树完全一致。工作负载树、事件和观察范围的 8 个顶层测试按此版本计入。SDK 在隔离的构建缓存下重新编译，通过 39 个测试，替代旧路径的 38 个。空库初始化、新旧切换和整套登录未在本次复核中实测。

### 复跑入口

每条命令在所示仓库的对应提交下运行。下表给的是入口，集成环境和缺失依赖需按仓库说明准备。构建、回放和在线验收的证据分别保存。

| 仓库 | 复跑入口 |
|---|---|
| manage-service | `go test -count=1 ./internal/app/alert ./internal/app/verify ./internal/app/k8s ./internal/app/approval`，进入 `sdk` 后验证 `go test -count=1 ./inventory` |
| manage-agent 与 manage-plugins | 节点端执行 `go test -count=1 ./internal/k8sreport ./internal/reconcile`，插件仓的 `policy` 目录内执行 `go test -count=1 .` |
| ark | `go test -count=1 ./internal/cmdb`，两个 MySQL 集成用例分别要求独立的空测试数据库。不能使用已有业务库 |
| ai-service | `go test -count=1 ./internal/diag/eval`，`go run ./cmd/diageval -mode=fake -coverage-md <临时输出路径>` |
| ai-agent | `go test -count=1 ./internal/mode -run 'Test(ListNodes.*\|GetNode\|BuildDiagContext.*\|.*ManageClient.*\|ProjectLookup.*\|DiagRejects.*\|SessionsAndCancel)$'` |
| kubuddy-service | `go test -count=1 ./biz/service ./biz/rpc -run 'Test(AggregateTree\|EventMessageFits\|.*Observer\|ObservePods\|.*WorkloadTree\|.*WorkloadEvent)'` |
| kubuddy-sdk | `python3 tools/check-spec.py`，进入 `go` 后执行 `go test -count=1 ./rpc` |
| kubuddy-frontend | `node scripts/check-version-consistency.mjs` 和 `node scripts/check-api-groups.mjs` |
| manage-frontend | 在受支持 Node 版本下执行 `npm test -- src/manage/nav.test.ts src/pages/manage/utils/alert-signal.test.ts src/pages/manage/utils/alert-verification.test.ts src/pages/manage/utils/alert-rule-input.test.ts src/pages/manage/components/AlertVerification.test.ts src/pages/manage/components/AlertDiagnosis.test.ts` |
| deploy | `python3 -B -m unittest discover -s ai-agent` 和 `python3 scripts/check-release-consistency.py`。分别查看历史标签与主分支的 `release.yaml` |

进一步复核发布门槛时应带上原始报告、模型与构建版本、测试范围、可复跑命令、期望分母和未跑原因。没有真实环境数据时保留“未测”，不依据测试数量推导生产可用性。
