# Ark 轻量 CMDB 设计与实施基线

- 初稿日期为 2026-12-19，2026-12-22 更新 Manage 部门授权、双向登录与统一退出。
- 本文记录已实现的独立服务。[RFC-0002](../RFCs/RFC-0002-manage-ark.md) 记录单部门试运行、双部门验收、接口约定及后续计划。
- 相关文档包括[组织架构](../ARCHITECTURE.md)、[资源契约](./resource-contract.md)和 [Zeus 接入设计](./2026-12-18-zeus-oidc-integration-design.md)。

## 1. 产品与仓库

Ark 维护主机、集群、应用、负责人之间的归属和变更历史。Manage 负责主机管理、观测与运维。两者独立发布，通过 HTTP 协作。Ark 在 TuxBuddy 五平面和三条产品线之外，沿用[产品边界](../GOVERNANCE.md)。

| 项目 | 截至 2026-12-22 的记录 |
| --- | --- |
| 正式仓库 | [tuxbuddy/ark](https://github.com/tuxbuddy/ark) 已公开，默认分支 `main`。源码、版本、构建和部署文档均由该仓维护。台账和业务数据仍由各部署环境独立授权 |
| 接入方式 | Ark 从 Manage 只读拉取主机、部门和环境，向 manage-service 提供归属摘要，使用独立的 Zeus 客户端。Manage 的告警中心负责通知、确认与关闭 |
| 交付方式 | 自有镜像、存储和发布周期。Manage 的基础安装无需部署 Ark |

## 2. 现有能力

Go 1.27、Hertz、oekit、GORM 组成单进程服务，包含 API、定时同步和内嵌中文控制台。默认 SQLite，可选 MySQL。参考 [BK-Lite 资产关联](https://bklite.ai/docs/cmdb/feature/) 和[蓝鲸主机资源池](https://bk.tencent.com/docs/markdown/ZH/CMDB/3.10/UserGuide/Feature/ResourcePool.md)的使用方式，保留固定模型、未归属筛选、关系拓扑和字段历史。

| 类型 | 建档方式 | 示例用途 |
| --- | --- | --- |
| `host` 主机 | Manage 清单同步 | 查看主机属性、备注、归属和最近采集时间 |
| `cluster` 集群 | 手工或同步 Manage 环境 | 组织主机和应用，记录集群负责人 |
| `app` 应用 | 手工 | 关联部署环境和应用负责人 |
| `owner` 负责人 | 手工 | 记录联系对象，与登录账号分开维护 |

`ci_type` 在迁移时初始化这四种模型。`ci` 对同类型名称设唯一约束，另用可空唯一的 `external_key` 识别来源。`ci_relation` 的 `belongs_to` 从子项指向父项，允许多父项，拒绝重复、自环和间接环。关系增删会在两端记录。`ci_change_log` 与业务写入同一事务，保留操作者、时间、字段及新旧值。

在用且没有任何出向归属的主机可通过「未归属主机」筛选。主机和应用都可以指向同一个集群，不能据此推断应用运行在哪台主机上。已有一个父项也无法证明业务负责人已确认。

## 3. Manage 数据接入

Ark 用 `read` 范围的服务账号，通过 `X-API-Key` 请求 `GET /api/v1/agents?page=1&page_size=100`。启动时执行一次，此后默认每 5 分钟同步，单轮上限 2 分钟、10 万条。未配置来源时可独立维护手工台账。

| 来源 | 当前处理 |
| --- | --- |
| `id` | 保存为字符串 `manage_host_id`，来源键为 `manage:<id>`。仅基础同步允许缺失时回退到主机名和 IP 组合 |
| `project_id`、`cluster_id` | 非零时保存为 `manage_project_id`、`manage_cluster_id`。指定固定来源后，同步部门名称并按来源、部门、环境编号建集群和归属关系 |
| `hostname`、`ip`、`os_name`、`os_kernel`、`arch`、`cpu_count`、`memory_kb` | 白名单字段写入主机属性，内存按 KiB |
| `agent_version`、`last_seen_at` | Agent 版本和最近心跳，心跳按 Unix 秒保存 |
| `agent_uuid` | 开启环境同步后作为稳定资源引用。首次升级在备份库预览并核对旧 ID、主机属性、项目与 UUID，使用一次性 `ARK_MANAGE_BINDINGS` 映射，核对后移除 |
| 维护人、业务层级、运营产品 | 继续由 Manage 维护。人工在 Ark 标注应用和负责人的部门并建立关系 |

- 整轮分页校验通过后才应用清单。失败或漏报时保留原台账，禁止据此自动删除或退役。最近一次运行统计在内存中。启用环境同步后，成功时间、来源和主机绑定持久化。
- 采集主机可手工改状态、备注和关系。同步保留这些内容，单纯心跳和采集时间变化不写字段变更。与手工主机重名时跳过并记录告警。
- 当前只支持单一数据源。独立 Manage 实例之间可能复用数字编号，更换来源前须隔离数据库。禁止将数字编号当成 Ark 主键。

## 4. 控制台、接口与权限

契约源为 Ark 仓库的 `idl/openapi.yaml`，生成 `docs/openapi.json` 和 `docs/routes.json`。正式环境用 Zeus OIDC 授权码与 PKCE 登录。服务端回调为 `/api/v1/auth/oidc/callback`，浏览器通过 HttpOnly Cookie 持有会话。业务写请求额外携带 `X-Ark-Request: 1`。

| 用户操作 | 已有接口 |
| --- | --- |
| 查看模型、台账和未归属主机 | `GET /api/v1/ci-types`、`GET /api/v1/cis?type=host&unassigned=true` |
| 查看属性、双向关系与最近 100 条变更 | `GET /api/v1/cis/{id}`，拓扑使用 Ark 自己的 CI 编号 |
| 新建手工项、修改资产 | `POST /api/v1/cis`、`PUT /api/v1/cis/{id}`。主机只能由同步创建 |
| 添加、解除归属 | `POST /api/v1/cis/{id}/relations`、`DELETE /api/v1/cis/{id}/relations/{rel_id}` |
| 按当前可见范围追溯变更 | `GET /api/v1/changes` |
| 查同步摘要、手动同步 | `GET /api/v1/sync`、`POST /api/v1/sync` |
| 查看和撤回同步批次 | `GET /api/v1/sync/batches`、`POST /api/v1/sync/batches/{id}/revert`。按时间倒序撤回最近一次未撤回的托管关系变动，保留人工关系和历史 |

**组合部署**　Ark 设置 `ARK_AUTHORIZATION=manage`。用同一 Zeus 身份先登录 Manage，由管理员分配部门。Ark 逐次调用 `POST /internal/v1/ark/access`，按 `iss + sub` 获取已授权部门、角色和当前主机与环境键。`X-Ark-Project` 可选择其中一个部门。成员只读，部门管理员可维护本部门资产和关系。超级管理员可选择全库执行同步和撤回。列表、总数、详情、关系两端和历史按当前可见范围过滤。未能安全标注部门的变更只在全库展示。详见 [RFC-0002](../RFCs/RFC-0002-manage-ark.md)。

**独立部署**　未启用部门授权时，准入用户仍可维护全库。请限制 Zeus 客户端，必要时再指定 `ARK_OIDC_ALLOWED_SUBJECTS`。采集 API Key、归属摘要 `ARK_CONTEXT_TOKEN`、授权查询 `ARK_ACCESS_TOKEN` 及退出密钥 `ARK_LOGOUT_KEY` 分别生成和保管。`POST /internal/v1/asset-context/batch` 的来源、部门白名单和资源校验保持独立。

## 5. 部署与验收

支持 Compose 与 Kubernetes 单实例部署。部署步骤、环境变量和 Secret 要求见 Ark 仓库 `README.md`、`docs/kubernetes.md`。运行环境的地址和凭据由部署侧维护。

- **已核对**　K3s 上的 7 台主机均沿用原 CI，新增 1 个环境和 7 条环境关系。Manage 列表、详情和手动选择 AI 附件已核对，未登录的业务请求返回 401，授权请求到达 Zeus 登录页。
- **第二轮验收**　已核对 Zeus 普通账号回调、本地退出、跨部门隔离、同步撤回和停用降级。见 [RFC-0002 验收记录](../RFCs/RFC-0002-manage-ark.md)。第二轮未覆盖跨应用会话吊销。
- **部门与退出验收**　[20 环境](https://github.com/tuxbuddy/deploy/blob/main/docs/20-zeus-sso.md) 已验证无部门拒绝、成员只读、管理员编辑、角色降级、撤销和停用。Manage 与 Ark 各自换票。从任一站发起统一退出并完成浏览器跳转后，两端旧会话均返回 401。其他浏览器保留登录，直接在 Zeus 退出仍依赖后端通知。
- **归属查询**　前端 `d36b82f` 继续使用部门内按页批查的接口。桌面和手机都能筛选待确认、同步待处理及受限或不可用的主机。测试环境用 51 台模拟主机核对请求页码和批次，20 环境现场检查 7 台真实主机。补齐演示应用和负责人后 7 台均已关联。第二部门只有联调环境和演示资产，未复制主机。
- **回归场景**　在隔离库测试重复同步、改名、保留手工备注、环检测、关系增删日志、分页失败和只更新心跳。避免在真实台账创建演示数据。

## 6. 范围与取舍

沿用拉取模式，避免在 Agent 增加发现通道。首版未引入模型设计器、机房机柜模型、SSH/SNMP 探测、变更工单、通用告警、时序存储、多租户和 RBAC。初稿比较过 Manage 内完整资产模块和 YAML/Git 台账，当前选用独立 Ark 管理配置项。Manage 只读展示已授权摘要，原有资产表单、任务和审计继续由控制面维护。
