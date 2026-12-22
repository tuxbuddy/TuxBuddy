# RFC-0003 · TuxBuddy 产品入口、仓库分工与控制台导航

- 状态：Review（主流程已实施，跨环境升级与回退待验证）
- 日期：2026-12-21
- 影响范围为组织仓、官网、Manage 交付及控制台、AI 套件和 Ark。System Monitor 保留独立入口。
- 依据包括[仓库地图](../GOVERNANCE.md)、[产品边界](../ARCHITECTURE.md)、[版本兼容](../COMPATIBILITY.md)、[资产归属](RFC-0002-manage-ark.md)和[控制台工作台规划](https://github.com/tuxbuddy/TuxBuddy/issues/17)。

## 本轮决策

1. `manage` 原仓已改名为 **`tuxbuddy/deploy`**，保留历史、既有 Manage 部署路径和产品名。由它交付 Manage 基础套件、可选的 Ark 接入和 AI 独立套件。独立 AI 安装无需拉起 Manage。
2. 独立 AI 的交付入口已迁入 [deploy/ai](https://github.com/tuxbuddy/deploy/tree/main/ai)。组织现有 10 个活跃仓和 1 个私有只读归档仓。`ai-service` 与 `ai-agent` 继续独立开发和发版。
3. 日常运维从 **TuxBuddy 控制台** 进入。主机资产、告警、业务归属和诊断共享部门上下文。部门成员使用 **Ark CMDB** 查阅台账，管理员在授权范围内维护资产。终端用户和单机排障用户仍可直接使用 TuxBuddy AI 和 System Monitor。

**当前入口**　[安装与升级](https://tuxbuddy.github.io/deploy/) · [独立 AI](https://github.com/tuxbuddy/deploy/tree/main/ai) · [控制台指南](https://tuxbuddy.github.io/deploy/user-guide/) · [Ark CMDB](https://github.com/tuxbuddy/ark)。Ark 已公开，访问运行中的资产仍需登录和授权。

## 一、仓库与产品名

| 用户找什么 | 现有代码仓 | 产品名与职责 |
| --- | --- | --- |
| 官网、项目说明、契约 | `tuxbuddy.github.io`、`TuxBuddy` | 官网按「管理多台主机、诊断本机、使用 AI、接入 CMDB」导流。组织仓维护规范和兼容矩阵 |
| 安装、升级和回滚 | `deploy` | **TuxBuddy Deploy**。原 `manage` 承接套件部署、版本配对、离线包、运维脚本和安装文档。旧 `ai` 保留历史和原有读取权限 |
| 浏览器控制台 | `manage-frontend` | **TuxBuddy 控制台**。当前保留仓库名。未来若多个产品共用同一个 Web 外壳并独立发版，再评估 `console` |
| 主机、权限、告警、运维 | `manage-service`、`manage-agent` | **TuxBuddy Manage**。前者负责控制面，后者为主机采集与执行端 |
| 业务归属与变更维护 | `ark` | **Ark CMDB**。保持一个 Go 程序和内嵌管理页，独立存储、版本和登录。接入示例随 Deploy 提供 |
| 智能诊断、终端助手 | `ai-service`、`ai-agent` | **TuxBuddy AI**。前者编排模型和工具，后者显示为「AI 终端助手」，与主机 Agent 区分 |
| 单机诊断 | `system-monitor` | **System Monitor**。保留 GUI、TUI 和 MCP，独立使用 |

选择 `deploy` 的理由很实际。用户看到 `git clone …/deploy` 就知道从哪里安装，导航、日志和告警仍可使用 Manage 这个产品名。`platform` 容易与控制面混淆，`releases` 容易被当作产物下载仓。`distribution` 能覆盖发行职责，但对找 Compose 与 Helm 的用户不够直观。组织名已是 `tuxbuddy`，无需再加同名前缀。

本轮保留 Go 模块、软件包、镜像名、systemd 单元、Helm release 和 Zeus 客户端。GitHub 简介、官网和文档入口使用 TuxBuddy Deploy、TuxBuddy 控制台、TuxBuddy AI 和 Ark CMDB。

## 二、交付目录与升级路径

独立 AI 位于 `ai/`。Manage 沿用原有的 [Manage 的 Compose](https://github.com/tuxbuddy/deploy/blob/main/docker/compose.yaml)、[现有 Helm Chart](https://github.com/tuxbuddy/deploy/tree/main/k8s/manage) 和 [Kustomize](https://github.com/tuxbuddy/deploy/tree/main/k8s)。已检出原仓的用户可执行 `git remote set-url origin https://github.com/tuxbuddy/deploy.git`。Argo CD 同步修改 `repoURL`。

```text
deploy/
├── release.yaml              # 组合发行与兼容声明
├── docker/                   # Manage 与面板版，保留原命令
├── k8s/                      # manage/、base/、overlays/ 保持原路径
├── systemd/、scripts/        # 节点安装、离线包、巡检和升级
├── docs/、website/           # 统一安装入口与部署说明
├── ai/                       # 独立 AI，单独选择、单独回滚
│   ├── docker/、configs/、deploy/systemd/
│   ├── k8s/ai/
│   ├── scripts/ci/、scripts/backup.sh
│   └── docs/、site/         # 过渡期保留离线站点
└── .github/workflows/        # Manage 和独立 AI 按路径运行不同检查
```

| 安装需求 | 应交付的组合 | 保持独立的部分 |
| --- | --- | --- |
| 集中运维 | Manage 控制面、Web 和主机 Agent | 未启用 Ark 或 AI 时，监控、告警和运维仍可用 |
| 补充 CMDB | Manage 加 Ark 的地址、来源、部门白名单与 Secret 引用 | Ark 的镜像和升级步骤继续由 [Ark](https://github.com/tuxbuddy/ark) 维护。Deploy 只记录验证过的配对与示例 |
| 控制台内 AI | Manage 现有 AI 接入和 `ai-service` | 同一套部署只接一套 AI 服务，避免额外启动独立套件 |
| 独立 AI | `ai/docker` 或 `ai/k8s/ai`，按需启用诊断网关和依赖 | 无 Manage 时不开放依赖用户委托的 Manage 工具 |
| 仅安装终端助手 | `ai-agent` 的安装包与安装脚本 | 无需部署控制台或数据库 |

**文件归属**　独立 Compose、Chart、配置、整套备份、安装联调、离线站点进入 `deploy/ai`。组件自己的编译、打包和安装参数由 [ai-service](https://github.com/tuxbuddy/ai-service) 和 [ai-agent](https://github.com/tuxbuddy/ai-agent) 维护。过渡期保留两套兼容安装脚本，核对参数后改为调用锁定版本的组件安装器。官网承接产品介绍，Deploy 承接操作文档。Chart 引用的站点资源随包生成，保留离线访问。

**数据边界**　Compose 项目名继续为 `manage`、`manage-panel`、`ai`。保留 `ai_service-data` 和 `ai_diaglite-data`。Helm 继续使用各自的 Chart 名、版本、namespace、release、PVC 和 Secret。独立 AI 备份与 Manage 备份分别验证恢复。禁止用新容器能启动来推断旧数据已接回。

## 三、前端页面按任务重排

[旧版导航](https://github.com/tuxbuddy/manage-frontend/blob/a20a683/src/manage/nav.ts) 共 26 个菜单项，其中 12 个在系统管理。原来的[部门总览](https://github.com/tuxbuddy/manage-frontend/blob/a20a683/src/pages/manage/Dashboard.vue)和[主机](https://github.com/tuxbuddy/manage-frontend/blob/a20a683/src/pages/manage/Instances.vue)均挂载 `HostList`。新版用工作台承接首页，合并重复入口，旧总览书签仍可到达主机列表。

| 一级入口 | 页面和操作 | 对应路由，省略 `/manage/` |
| --- | --- | --- |
| 工作台 | 当班告警、失败任务、主机异常。部门概览放在页首，强调需处理的事项 | `workbench`。登录无指定深链、点击 Logo 时进入 |
| 主机与资产 | 主机、环境、业务归属。主机详情区分「固资与维护人」和「应用与负责人」 | `instances`、`clusters`、`instances?view=ownership`。归属视图复用主机列表 |
| 观测与诊断 | 系统健康、瓶颈分布、内核时间线、告警中心、AI 系统诊断 | `monitoring`、`monitoring/bottleneck`、`monitoring/kernel-timeline`、`alerts`、`ai` |
| 安全 | 漏洞管理、安全基线 | `security`、`security-baseline` |
| 运维 | 命令助手、远程终端、运维任务 | `commands`、`terminal`、`operations` |
| 系统管理 | 组织与权限、节点接入、软件分发、审计，分组展开 | `projects`、`organization`、`users` / `agents`、`plugins`、`relay` / `artifacts`、`repositories`、`repository-tasks`、`repository-nodes`、`repository-sources` / `audit` |

- **兼容已有习惯**　旧 `dashboard` 与 `/overview/dashboard` 保持主机列表语义，重定向到 `instances` 并保留合法部门和筛选。普通登录、OIDC、点击 Logo、部门切换与旧书签分别回归。顶栏显示当前部门，切换后清空旧主机、抽屉、告警与 AI 附件，服务端重新验权。登录已有合法回跳地址时优先返回原页面。
- **从告警找人**　点击告警进入详情，展示当前归属和最近配置变更。进入主机详情后仍保留部门和来源告警。提问前重新读取授权摘要，用户可移除 AI 附件。负责人和联系方式不进入附件。
- **从主机补归属**　示例「已匹配环境，应用待确认，主机负责人待确认」。缺少业务关系与同步失败分开。部门内先按当前页展示，只有后端支持带权限的全量统计后才展示总数或全局筛选；原有「未归属」口径不变。停用时隐藏归属视图，过期和无权时清空敏感内容。
- **Ark 台账**　保留资产台账、关系拓扑、变更记录和同步批次。已授权用户从 Manage 顶栏带当前部门进入，Ark 可返回控制台。组合部署下每次操作实时核对 Manage 的部门角色。成员只读，部门管理员在当前范围维护，超级管理员可进入全库执行同步和撤回。两站使用独立客户端和 Cookie，支持同一浏览器统一退出。
- **实现位置**　沿用现有 `src/manage/nav.ts` 驱动侧栏、面包屑和权限过滤，视图切换按 path 与 query 判定。同步更新 `nav.test.ts`、`router/index.js`、`projectScope.ts`、`oidc.ts` 和壳层。软件仓库仍归系统管理，用户管理和操作记录仍仅超管可见。沿用 Vue 3、Element Plus，聊天控件按需加载。Ark 共用术语、状态和样式规范，保留 Go 内嵌交付。

## 四、迁移与验证记录

| 项目 | 已完成 | 验证范围 |
| --- | --- | --- |
| 交付仓合并 | [迁入独立 AI](https://github.com/tuxbuddy/deploy/commit/b4d00f5)，[更新仓库入口](https://github.com/tuxbuddy/deploy/commit/a602d44) | 原仓 ID 保持不变，旧 Git 地址和新地址读取同一主分支。安装和部署示例已切换，镜像命名与原 Manage Chart 名保持不变 |
| AI 安装与恢复 | [独立 CI](https://github.com/tuxbuddy/deploy/actions/runs/50809625993) 覆盖 Compose、Helm、安装器、产品站和恢复演练 | 两个测试卷分别恢复到新空卷，另验 SQLite 完整性。隔离 Compose 实测三个服务启动和强制重建，未接生产模型或远程执行目标 |
| 控制台 | [任务导航和归属视图](https://github.com/tuxbuddy/manage-frontend/commit/945c543)，[OIDC 默认入口](https://github.com/tuxbuddy/manage-service/commit/8c82258) | 浏览器以模拟账号检查旧链接、部门切换、归属受限和停用。首轮试用集群只更新了前端，核对静态资源和登录跳转。旧环境有显式 OIDC 落地路径时由管理员决定是否调整 |
| 部门授权与退出 | [Manage 前端](https://github.com/tuxbuddy/manage-frontend/commit/a5b328c)、[后端](https://github.com/tuxbuddy/manage-service/commit/1cb3342)、[Ark](https://github.com/tuxbuddy/ark/commit/cec2049) | [20 环境](https://github.com/tuxbuddy/deploy/blob/main/docs/20-zeus-sso.md)已验证双向登录、授权变更即时生效及统一退出，保留另一浏览器的会话 |
| 业务归属 | [归属筛选与主机分页](https://github.com/tuxbuddy/manage-frontend/commit/d36b82f) | 20 环境的 7 台实机均关联环境、演示应用和负责人，资料待确认、同步待处理及受限或不可用均为 0。另用 51 台模拟主机验证翻页、失败重试和停用降级 |
| 控制台诊断 | [发布包检查](https://github.com/tuxbuddy/manage-frontend/blob/a5b328c/scripts/e2e/release.mjs) | 通过 Manage 代理 `/api/v2/ai/`。提问时复核当前主机归属，切换部门后丢弃旧上下文。20 环境使用实机数据和本机模拟回复验收，未接外部模型 |
| 官网与指南 | [分场景入口](https://github.com/tuxbuddy/tuxbuddy.github.io/commit/c459440)，[旧版页面转向](https://github.com/tuxbuddy/tuxbuddy.github.io/commit/c1af030) | 保留 37 个旧文档页面，浏览器跳转保留路径、查询参数和锚点。Web 应用继续使用 `#/manage/*` |
| 私有旧仓 | 主分支 `a20be60` 已增加迁移说明，原版基线 `74733ec` 仍可检出 | 旧仓只读归档，保留提交、分支和原账号读取权限。安装入口至少保留一个兼容发行周期，未安排删除 |

### 升级与回退

- 已有 Manage 检出可只更新远端。旧 AI 用户应另行检出 `deploy`，对照 `ai/` 合并本地配置，保留原卷和凭据。停写并验证备份之后再切换。不要让新旧服务同时写入同一数据库。
- 前端回退使用上一版镜像摘要。服务端、部署清单和独立 AI 依各自的版本单独回退。若旧仓仍有维护需求，可由组织管理员解除归档。
- 独立安装默认没有远程执行凭据。选择 Manage 执行后端时，单独配置服务地址和有权操作目标部门的令牌。选择 Ansible 时另备镜像、主机清单和凭据。

### 尚未覆盖

已检查组织公开引用、私有旧仓状态和一套 K3s 的 Argo CD 来源。其他集群、外部克隆、组织外流水线及其令牌权限仍需各环境维护者核查。Helm 模板和 Compose 测试不代表已执行生产 MySQL、Redis、既有 PVC 的升级和回退。新发行版本仍需核验镜像来源、版本配对、长连接和实际远程任务。
