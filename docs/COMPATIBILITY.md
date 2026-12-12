# TuxBuddy 跨仓兼容策略（COMPATIBILITY）

> 状态：生效中（矩阵随各仓发版回填）· 最后核对：2026-12-13

本文定义 TuxBuddy 组件间的版本兼容规则与配对矩阵。原则：**协议类契约带版本号；新增字段向后兼容；破坏性变更走 RFC + Legacy Adapter + 兼容窗口。**

## 1. 版本策略

- 各仓独立版本与 Release；跨仓组合分发以统一发行清单为准（`release.yaml`，tuxbuddy/manage#1 落地后生效）。
- 对外接口（REST `/api/v1`、agent 接入端点、插件协议、MCP 工具面）的变更分级：
  - **兼容性新增**（加字段、加端点、加可选参数）：随常规版本发布，旧客户端不受影响；
  - **行为变更**（默认值、状态语义、错误码）：PR 中说明 + 各仓 CHANGELOG + 更新本文件；
  - **破坏性变更**（改字段语义、删端点、改状态机）：先提 RFC，提供 Legacy Adapter 过渡（参照 manage-service#5 的旧 TCP 帧 / tRPC / HTTP 收敛方案），并给出下线时间。
- 未声明的输入必须明确拒绝：如遥测载荷未知 `data_type` 返回可诊断错误，不做猜测性解析（manage-service#8）。

## 2. 配对兼容矩阵（骨架）

矩阵值：✔ 兼容 · ~ 经适配层兼容 · ✘ 不兼容 · ? 待发版确认。

| 组件对 | 接口 | 状态 | 说明 |
| --- | --- | --- | --- |
| manage-service ↔ manage-agent | HTTP `/api/v1/agents/*`（注册/心跳/仓库配置/命令任务） | ✔ | 当前唯一受支持的新通道；per-agent 令牌 + 可选 mTLS |
| manage-service ↔ manage-agent（存量） | 旧 TCP 帧协议（`AGENT_TCP_LISTEN_ADDR`） | ~ | 存量节点兼容层；新能力不再增强旧协议，逐步迁移（manage-service#5） |
| 外部系统 ↔ manage-service | 旧 tRPC 二进制协议（`LEGACY_TRPC_LISTEN_ADDR`） | ~ | 仅存量对接保留，随 Legacy Adapter 收敛（manage-service#5） |
| manage-frontend ↔ manage-service | REST `/api/v1` + 响应信封 `{code, message, data}` | ✔ | 客户端规划改由 IDL 生成（manage-frontend#1） |
| manage ↔ manage-service/agent/frontend | 部署编排（Compose/systemd/Helm） | ? | 随 manage#1 发行清单回填版本配对 |
| ai-service ↔ manage-service | `MANAGER_BASE_URL` 业务工具（REST） | ✔ | ip→agent_id 解析等语义随 Resource Contract（manage-service#6）演进 |
| ai-service ↔ ai-agent | OpenAI 兼容 `/chat/completions`、MCP stdio | ✔ | 双方共享 goagent-kernel/runtime 版本要求见各仓 README（收敛中：ai-service#3、ai-agent#1） |
| AI 客户端 ↔ system-monitor | MCP stdio（33 工具 + 3 诊断 prompt） | ✔ | 工具清单三处同步不变量（mcp.rs / mcppolicy.rs / SKILL.md / README） |
| manage-agent ↔ 插件 | 插件 SDK + protobuf（`plugins/protocol`） | ~ | 版本协商与能力声明落地后升级为带版本兼容（manage-agent#6）；未知 `DataType` 拒绝（manage-service#8） |
| manage-agent ↔ system-monitor | 深度诊断插件 / 共享探针产物与证据契约 | ? | 按共享证据契约对齐（system-monitor#43 已关闭，落地于 Evidence Contract） |

## 3. 时间与数据语义兼容

- 遥测补发：`observed_at`（节点侧发生时间）与 `ingested_at`（服务端入库时间）分离；断链补发保留原始时间（manage-service#8）。
- 任务终态：统一含 `Unknown` 的状态机（manage-service#3）；旧协议的 Timeout 语义经 Legacy Adapter 映射，不要求一次性重写。
- ClickHouse 未启用时的降级行为必须明确（关系库摘要或明确拒绝并记录），不得静默丢数据（manage-service#8）。

## 4. 升级与存量迁移

- 升级顺序：控制面先行且对上一代 agent 保持兼容窗口，随后存量节点滚动升级（参照 manage 仓 `docs/agent-fleet-upgrade.md`）；旧安装用 `scripts/migrate-to-manage-agent.sh` 原地迁移，agent 身份与证书不变。
- 仓库数据迁移：旧 revision/分发以 `legacy` 状态保留元数据，不被 agent 拉取（manage-service 迁移语义）。
- 插件兼容：宿主升级后旧插件经版本协商，不兼容时明确拒绝加载，禁止"尽力而为"（manage-agent#6）。

## 5. 破坏性变更流程

1. 提 RFC（本仓 `RFCs/`），包含：动机、受影响配对、迁移路径、Legacy Adapter 方案、下线时间表。
2. RFC 通过后在对应实现仓开 issue，并在本文件矩阵中改状态为 `~`（经适配层兼容）。
3. 破坏性变更随主版本/次版本发布（各仓 semver 约定），CHANGELOG 声明；兼容窗口结束前至少一个发布周期。
4. 契约规范（`docs/specs/`）同步升版本号并在"兼容策略"章节记录差异。

## 6. 矩阵维护

- 各仓发版 PR 有义务回填 §2 矩阵相应行（版本列由 release.yaml 统一生成后改为引用）。
- 文档链接检查进组织级评审核对范围（GOVERNANCE.md §6）。
