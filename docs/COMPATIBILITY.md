# TuxBuddy 跨仓兼容策略（COMPATIBILITY）

> 状态：生效中 · 2026-12-21 核对 Manage 组合发行、Agent 通道及 Ark 接入范围。2026-12-27 补充单机演练和 KuBuddy 独立安装范围。

本文定义 TuxBuddy 组件间的版本兼容规则与配对矩阵。原则：**协议类契约带版本号；新增字段向后兼容；破坏性变更走 RFC + Legacy Adapter + 兼容窗口。**

## 1. 版本策略

- 各仓独立版本与 Release；跨仓组合分发以统一发行清单为准（[deploy/release.yaml](https://github.com/tuxbuddy/deploy/blob/main/release.yaml)）。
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
| manage-service ↔ manage-agent（存量） | 旧 TCP 帧协议 | ✘ | manage-service v0.3.0 与 manage-agent v0.5.0 已移除旧协议，使用 HTTP 控制面 |
| 外部系统 ↔ manage-service | 旧 tRPC 适配与二进制协议 | ✘ | manage-service v0.3.0 已移除该入口，使用 REST API |
| manage-frontend ↔ manage-service | REST `/api/v1` + 响应信封 `{code, message, data}` | ✔ | 客户端规划改由 IDL 生成（manage-frontend#1） |
| Ark v0.1.0 → manage-service v0.2.0 | `GET /api/v1/agents`，服务账号 `read` | ✔ | 2026-12-20 核对了 7 台主机的清单导入 |
| Ark v0.1.0 → manage-service v0.3.0 | 同一主机清单接口 | ✔ | 2026-12-21 升级前核对 7 台主机 |
| Ark v0.2.0 `c815e9e` ↔ manage-service `09b4330` + manage-frontend `a20a683` | 部门、环境和主机同步，授权摘要单查与批查 | ✔ | [单部门试运行](./RFCs/RFC-0002-manage-ark.md)，按提交构建，未更改组合发行版本 |
| Ark v0.3.0 `35adc5f` ↔ manage-service `be9944c` + manage-frontend `a20a683` | 归属查询、跨部门隔离、批次撤回、离线降级 | ✔ | [第二轮部署验收](./RFCs/RFC-0002-manage-ark.md)。AI 工具注册与真实模型调用分开验收 |
| deploy ↔ manage-service/agent/frontend | Compose、systemd、Helm、Kustomize | 见发行清单 | Manage Chart 0.8.0。仓库改名后保留 `k8s/manage`、镜像名和 Compose 项目名 |
| deploy/ai ↔ ai-service、ai-agent | 独立 Compose、Helm、安装和备份 | 分项验证 | AI Chart 0.2.0，配对目标见发行清单。验证范围见 [RFC-0003](./RFCs/RFC-0003-product-repositories-console.md)，不代表所有生产数据升级路径都已验证 |
| ai-service ↔ manage-service | `MANAGER_BASE_URL` 业务工具（REST） | ✔ | ip→agent_id 解析等语义随 Resource Contract（manage-service#6）演进 |
| ai-service ↔ ai-agent | OpenAI 兼容 `/chat/completions`、MCP stdio | ✔ | 双方共享 goagent-kernel/runtime 版本要求见各仓 README（收敛中：ai-service#3、ai-agent#1） |
| AI 客户端 ↔ system-monitor | MCP stdio（33 工具 + 3 诊断 prompt） | ✔ | 工具清单三处同步不变量（mcp.rs / mcppolicy.rs / SKILL.md / README） |
| manage-agent ↔ 插件 | 插件 SDK + protobuf（`manage-plugins/protocol`，独立仓 [manage-plugins](https://github.com/tuxbuddy/manage-plugins)） | ~ | 版本协商与能力声明落地后升级为带版本兼容（manage-agent#6）；未知 `DataType` 拒绝（manage-service#8） |
| manage-agent ↔ system-monitor | 深度诊断插件 / 共享探针产物与证据契约 | ? | 按共享证据契约对齐（system-monitor#43 已关闭，落地于 Evidence Contract） |

## 3. 时间与数据语义兼容

- 遥测补发：`observed_at`（节点侧发生时间）与 `ingested_at`（服务端入库时间）分离；断链补发保留原始时间（manage-service#8）。
- 任务终态：统一含 `Unknown` 的状态机（manage-service#3）；旧协议的 Timeout 语义经 Legacy Adapter 映射，不要求一次性重写。
- ClickHouse 未启用时的降级行为必须明确（关系库摘要或明确拒绝并记录），不得静默丢数据（manage-service#8）。

## 4. 升级与存量迁移

- 升级到 manage-service v0.3.0 前，先确认所有存量节点已切换到 HTTP 控制面并完成注册、心跳与任务回执验证。确认协议兼容后再安排控制面与节点滚动升级，参考 deploy 仓 `docs/agent-fleet-upgrade.md`。
- 仓库数据迁移：旧 revision/分发以 `legacy` 状态保留元数据，不被 agent 拉取（manage-service 迁移语义）。
- 插件兼容：宿主升级后旧插件经版本协商，不兼容时明确拒绝加载，禁止"尽力而为"（manage-agent#6）。

### Manage 单机面板

[稳定来源与候选](https://github.com/tuxbuddy/deploy/blob/main/docs/release.md) 分开核验。Linux arm64、SQLite、无 AI 的[单机演练](https://github.com/tuxbuddy/deploy/blob/main/docs/panel-recovery.md)在备份副本验证了服务端 0.4.2 → 0.9.0、控制台 0.6.0 → 0.7.0、节点身份保留及两种恢复。历史重建和候选均限演练。0.9.0 尚缺[复测修复](https://github.com/tuxbuddy/manage-service/pull/163)，扩大试用前须重新出包验证。

**2026-12-28 候选复核**　[两份面板锁重建](https://github.com/tuxbuddy/deploy/blob/cbbc92b001cfb4fd186023356f8e7cf2d3ea8f52/docs/reports/c03/rebuild.md) 的公开附件全部相符，服务镜像配置与原锁均不符。暂停新增分发。三副本进程、MySQL、PostgreSQL 与整节点恢复的[隔离试验](plans/2027/phase-c-p0.md)不扩大单机兼容范围。

### KuBuddy 独立部署

当前使用[服务端和控制台 0.6.6](https://tuxbuddy.github.io/kubuddy/guide/versions.html)，新项目使用 [Go SDK v0.10.2](https://github.com/tuxbuddy/kubuddy-sdk/releases/tag/go/v0.10.2)。使用独立空库和测试集群。核对不同用户下的缓存、分页总数和撤权后的详情，再切换入口。

[服务端 0.6.0、0.6.1](https://github.com/tuxbuddy/kubuddy-service/issues/149) 与[同版控制台](https://github.com/tuxbuddy/kubuddy-frontend/issues/119)配对测试通过。两版服务端分别使用 MySQL 和 PostgreSQL 独立空库，均需重新登记集群和授权。这两版存在列表越权和会话失效后旧详情残留的问题，禁止用于共享访问。

按 [ADR-0003](./ADRs/ADR-0003-product-scope.md) 保留原实例、原 Web 和原 SDK，禁止混库或就地替换。[Go 配对记录](https://github.com/tuxbuddy/kubuddy-sdk/blob/a6b8abbb84dd5bdbc84d9fc24916e0e7d87fdd52/go/examples/release-pair/README.md) 分别验证 v0.9.0、v0.10.0 和更名后的 v0.10.1。[短名样例](https://github.com/tuxbuddy/kubuddy-sdk/blob/83e633203602628f6557de05140892010b78b1b4/go/examples/release-pair/README.md)只构建 v0.10.1。回切需预留原制品和消费方，保留各版本声明的模块路径。旧实例下线及后续破坏性变更均执行 §5。

**短名兼容**　旧 Go 项目固定 `github.com/tuxbuddy/ku-sdk/go@v0.10.1`，升级时一次性替换导入为 `github.com/tuxbuddy/kubuddy-sdk/go` 并选择 v0.10.2。原 `/ku/` 站点保留迁移入口。v0.6.6 同时提供新旧文件名。镜像只使用 `ghcr.io/tuxbuddy/kubuddy-service`，回退到 v0.6.5、v0.6.3 或 v0.6.2 时沿用原摘要。迁移前[核对工作负载选择器和 Nacos 注册名](https://tuxbuddy.github.io/kubuddy/guide/versions.html#从短名版本迁移)，不要让两套实例同时连接同一库。

## 5. 破坏性变更流程

1. 提 RFC（本仓 `RFCs/`），包含：动机、受影响配对、迁移路径、Legacy Adapter 方案、下线时间表。
2. RFC 通过后在对应实现仓开 issue，并在本文件矩阵中改状态为 `~`（经适配层兼容）。
3. 破坏性变更随主版本/次版本发布（各仓 semver 约定），CHANGELOG 声明；兼容窗口结束前至少一个发布周期。
4. 契约规范（`docs/specs/`）同步升版本号并在"兼容策略"章节记录差异。

## 6. 矩阵维护

- 各仓发版 PR 有义务回填 §2 矩阵相应行（版本列由 release.yaml 统一生成后改为引用）。
- **运行环境矩阵（内核 × 架构）见 §7**：其真相源在实现仓，本文件只登记覆盖范围与核对入口；增删档位不改本文件细节，只在覆盖范围变化时更新 §7.2。
- 文档链接检查进组织级评审核对范围（GOVERNANCE.md §6）。

## 7. 内核 × 架构兼容矩阵

> 与 §6 矩阵维护配套。§2 是**组件间配对**矩阵，本节是**运行环境**（内核 × 架构）矩阵；
> 真相源不同——本节的唯一真相源在实现仓，本文件只登记**覆盖范围与核对入口**，
> 不复制档位细节（避免两处漂移，同 Evidence Contract §4 的登记纪律）。

### 7.1 真相源与核对入口

| 项 | 位置 |
| --- | --- |
| 档位定义（机器可读唯一源） | `deploy/scripts/ci/kernel-matrix-tiers.yaml`（schema `ebpf-kernel-matrix-tiers/v1`） |
| 消费入口 | `python3 deploy/scripts/ci/kernel-matrix-tiers.py`（`list` / `default-list` / `get` / `dump` / `check`） |
| 执行脚本 | `deploy/scripts/ci/ebpf-kernel-matrix.sh` |
| CI 工作流 | `deploy/.github/workflows/ebpf-kernel-matrix.yaml`（nightly + 手动 dispatch） |
| 运行入口 | <https://github.com/tuxbuddy/deploy/actions/workflows/ebpf-kernel-matrix.yaml> |
| 报告产物 | `matrix-report.md` / `summary.json` / `matrix-result.json`（随 run artifact 分发） |

增删档位、换镜像、调期望**只改源文件**，不改脚本，也不改本节的档位细节。

### 7.2 覆盖矩阵（截至 2026-12-15 核对）

状态：✔ 已在 CI 验证 · ✘ 未通过 · ? 未跑

| 档位 id | 架构 | 发行版 | 内核 | 档位语义 | perf 门槛 | 最近一次 CI 验证 | 状态 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `old` | amd64 | Debian 11 | 5.10 | 降级档（degrade） | info | [run 49301554016](https://github.com/tuxbuddy/deploy/actions/runs/49301554016)（2026-12-14） | ✔ |
| `new` | amd64 | Ubuntu 24.04 | 6.8 | 全量档（full） | hard | [run 49301554016](https://github.com/tuxbuddy/deploy/actions/runs/49301554016)（2026-12-14） | ✔ |
| `arm64` | arm64 | Ubuntu 24.04 | 6.8 | 全量档（full） | info | [run 49221991922](https://github.com/tuxbuddy/deploy/actions/runs/49221991922)（2026-12-14） | ✔ |

**明确未覆盖**（未验证 ≠ 不支持；本矩阵不含的组合一律按「未验证」读，不得推断为可用）：

- 内核早于 5.10、Debian/Ubuntu 之外的发行版（**矩阵三档均为 Debian/Ubuntu，无国产档**；国产侧已有一次等价环境跑测记录——openEuler 24.03 LTS aarch64（QEMU/HVF 虚拟机，内核 6.6.0-28.0.0.34.oe2403.aarch64）跑 `verify-ebpf-kernel.sh` 全过，见 [system-monitor#73](https://github.com/TuxBuddy/system-monitor/issues/73) 关单评论与该仓设计档 §13；**麒麟 / 统信 / deepin / Anolis 仍无记录，虚拟机 ≠ 物理真机**）、amd64/arm64 之外的架构（riscv64 / ppc64le 等）；
- x86 两档 `default_run=true`（nightly `--tier both` 必跑），arm64 档 `default_run=false`（独立 job：nightly 必跑 + 手动 `tier=arm64`）。

**arm64 档生效核对（2026-12-14，对应 [deploy#11](https://github.com/tuxbuddy/deploy/issues/11) 判据 1/2）—— 已生效**：

- **进矩阵工作流并产出报告**：run 49221991922 的 `kernel-matrix-arm64` job 全绿（含「运行内核矩阵（tier: arm64）」步骤），证据 artifact `ebpf-kernel-matrix-evidence-arm64` 未过期；其中 `matrix-result.json` 记 `arch: aarch64` / `kernel: 6.8.0-147-generic` / `verdict: pass`、`attached: 9` `degraded: 1` `failed: 0`、`correctness_ok: 3` `correctness_fail: 0`，并带 `tiers_source.sha256` 可与 §7.1 源文件对账；
- **同一 correctness 场景在 arm64 上判真**：blockio / vfs / irq 三场景 PASS=1 FAIL=0；`vfs_pagefault` 为 PASS-DEGRADED（`page_fault_user` tracepoint 在 arm64 缺席 → 运行期 vmstat-only，doctor 仍判可用），降级**可见**、非静默（§7.3 口径）。

**尚未生效的部分（如实披露）**：

- **nightly（schedule）尚无绿跑**：cron `30 21 * * *` 与 arm64 job 的 `if: schedule || tier=arm64` 均已配置，但迄今**唯一一次 schedule 触发**（run 49256398161）两档都失败在构建步骤——上表 arm64 的成功证据来自 `workflow_dispatch`，nightly 双 job 并行首验仍待下一次调度；
- **[deploy#11](https://github.com/tuxbuddy/deploy/issues/11) 判据 3 已由等价环境记录满足（2026-12-15）**：[system-monitor#73](https://github.com/TuxBuddy/system-monitor/issues/73) 已关——openEuler 24.03 aarch64（QEMU 虚拟机，完整 guest 内核）跑测 `verify-ebpf-kernel.sh` exit 0，16 kind 中 15 ok + `blockio.latency` 显式 unsupported+reason，CI run 49349396910 绿后关单；注意：虚拟机 ≠ 物理真机、矩阵本身仍无国产档（见上方「明确未覆盖」）。

**最新运行状态**：[run 49301554016](https://github.com/tuxbuddy/deploy/actions/runs/49301554016)（2026-12-14）**成功**，x86 两档通过；arm64 档因 `default_run=false` 在该 dispatch 下 skipped（最近一次 arm64 成功见上表）。上一次 [run 49256398161](https://github.com/tuxbuddy/deploy/actions/runs/49256398161)（2026-12-14 09:38）两档均在「构建 ebpf-sensor 插件」步骤失败，根因是插件模块 go.mod 漂移（`go: updates to go.mod needed`），**不是内核回归**——manage-plugins `ebpf-sensor/go.mod` 已 `go mod tidy` 干净，本次复跑成功即为确认。

### 7.3 每档的期望降级语义

能力缺失时**不返回 0、不静默跳过**——按 [Evidence Contract](./specs/evidence-contract.md) §3.1 标 `quality=unsupported` 并带 `reason`：

| 场景 | doctor 判定 | 探针行为 | 证据口径 |
| --- | --- | --- | --- |
| 全量档（`new` / `arm64`） | 能力可用 | 必须 attach，attach 失败即矩阵 FAIL | `quality=valid` |
| 降级档（`old`，Debian 11 / 5.10） | BTF 依赖探针判不可用 | 无 BTF 依赖的基线探针必须 attach，其余结构化降级 | 降级探针 `quality=unsupported` + 原因；由 doctor 决策与 `probe.status` 事件留证据 |
| 运行期降级（如 `arm64` 档 `vfs_pagefault`） | doctor 仍判可用 | attach 成功但功能降级（`pf_mode=vmstat-only`） | `probe.status degraded` 注记**先于** `started`；主机侧记「已 attach 带降级」，计入达成与降级计数器，**不判「状态缺失」** |

**静默降级是禁止的**：降级必须在 doctor 决策或 `probe.status` 事件里可见，并进入 `summary.json` 的 `degraded` 计数。

### 7.4 漂移如何被发现

1. **档位源漂移闸**：`kernel-matrix-tiers.py --self-test` 对源文件做 schema 校验 + `dump`/`list` 对账 + 逐档 dry-run 接受性检查 + 干跑文案数字对账 + `expect`/`min_attached` 夹具；
2. **报告 ↔ 源对账**：`matrix-result.json` 记录源文件 `sha256`，CI 报告与源文件可逐字对账；
3. **文档链接**：本文件引用的路径进组织级评审核对范围（GOVERNANCE.md §6）。

**核对节奏**（与 §6 同口径）：

- **谁更新**：档位变更由 deploy 仓 PR 改 `kernel-matrix-tiers.yaml`；本文件只在**覆盖范围变化**（新增/移除架构或内核档）时更新 §7.2 表；
- **何时更新**：随档位变更 PR 同批，或每轮 nightly 后核对 §7.2 的「最近一次 CI 验证」列；
- **如何核对**：`kernel-matrix-tiers.py list` 取档位 → 与 §7.2 逐行比对 → 再到上面的运行入口核对最近一次成功 run。
