# Manage 与 Ark 接入 Zeus 的登录设计

- 2026-12-18 形成设计，2026-12-22 更新两端的部门授权与统一退出实测。
- 20 环境已验证从任一站开始登录都只需一次 Zeus 口令。从 Manage 或 Ark 发起统一退出并完成浏览器跳转后，两端旧会话都失效。直接在 Zeus 退出需要另行验证后端通知，详见[上线手册](2026-12-18-zeus-oidc-rollout-runbook.md)。
- 适用应用为 Manage（manage-service、manage-frontend）和 Ark（`tuxbuddy/ark`）。两者独立发布和保存会话。Zeus 负责认证，Manage 维护部门和角色。
- 上游规范：zeus 仓 `docs/oidc-integration-standard.md`（协议事实源以其 discovery 与现网为准；本文只写 TuxBuddy 侧的契约与缺口）
- 实现追踪：manage-service issue #23（OIDC RP 首版）

## 0. 角色与范围
- **zeus = OP（IdP）**：discovery / JWKS / authorize / oidc/token / userinfo / introspect / revoke / endsession（+ back-channel logout）。
- **TuxBuddy 应用 = 机密 RP**（authorization code + PKCE S256），浏览器为 user-agent。
- **不在范围**：zeus 侧管理页/客户端登记面改造（属 zeus 仓自身设计）；TuxBuddy 自建 IdP；SAML/LDAP；ai-service / system-monitor / ai-agent / manage-agent（无浏览器登录面）。

## 1. 现状与问题

### 1.1 当前接入范围

#### A. manage 控制面（manage-service + manage-frontend）
- 后端已实现（issue #23）：`manage-service/internal/app/auth/oidc.go`（discovery、PKCE、AES-256-GCM 加密 Cookie state/nonce/verifier、验签、JIT/绑定、back-channel）、`oidc_logout.go`（RP 发起登出与无 fragment 中转）与 `internal/transport/http/parity/oidc.go`（`GET /api/v1/auth/oidc/status|login|callback|logout|logout/callback`、`POST /api/v1/auth/oidc/backchannel-logout`）。
- 配置 `AUTH_OIDC_*`：见 `internal/conf/config.go`（enabled / issuer_url / client_id / client_secret 仅 env / redirect_url / scopes / email_claim / link_by_email / login_redirect / post_logout_redirect；原 admin_claim(_value) 已按 Q2 移除）。
- 会话存储：`user_sessions` 数据库表（多副本共享、可吊销）。记录登录来源与 OIDC `iss/sub/sid/jti`，back-channel 按 `sid` 精确吊销对应 OIDC 会话，保留其他设备与本地口令会话；会话签发/写入 DB 失败时登录 fail-closed。
- **前端已接**：`Login.vue` 改为「统一身份登录（SSO）」主入口 + 分隔线「或使用本地账号」+ 本地表单兜底（未启用 OIDC 时原样）；新增两个独立全屏过渡页：发起页 `/#/manage/sso/redirect?redirect=…`（250ms 后跳 IdP，可取消改用本地账号）与回调页 `/#/manage/sso/callback?redirect=…` 或 `?sso_error=<code>`（恢复会话→成功提示→回深链；失败展示中文文案 +「重新使用统一身份登录」/「使用本地账号登录」）；`Login.vue` 仍保留旧 `?sso_error=` 横幅兼容；`ManageLayout.vue` 提供「统一退出」菜单项；`redirectToLogin()` 保留当前深链；需以 `VITE_AUTH_MODE=cookie` 构建。
- 路由为 hash 模式（`src/router/index.js:273-274` `createWebHashHistory()`）。
- 回调统一落到 SSO 回调页：成功 302 `/#/manage/sso/callback?redirect=<return_to 或 AUTH_OIDC_LOGIN_REDIRECT>`（URL 不含 token），失败 302 `/#/manage/sso/callback?sso_error=<白名单 code>`（`state` 已验真时附带 `redirect`，供重试保留深链；原始细节只进服务端日志）；拒绝重复 `state`/`code` 参数；IdP `error` → `idp_error`。
- state 为 AES-256-GCM 加密 HttpOnly Cookie（Q1，`oidc.go`）：按 state 派生 Cookie 名（`manage_oidc_state_<hash16>`，并发登录互不覆盖），TTL 10 分钟，回调即清除；内容含 `state/nonce/verifier/redirect_uri/return_to/created_at`，回调换票只用 state 内 `redirect_uri`；全副本共享 `AUTH_JWT_SECRET` 派生密钥。
- `redirect_uri`：显式 `AUTH_OIDC_REDIRECT_URL` 优先；否则请求 origin 命中 `AUTH_OIDC_PUBLIC_ORIGINS` 白名单才推导 `<origin>/api/v1/auth/oidc/callback`，未命中 400 + `redirect_origin_not_allowed` 日志。
- Manage 仅在 Cookie 模式展示 SSO 登录和统一退出。缺少客户端密钥、有效 issuer、客户端 ID、非开发 JWT 密钥或可用回调配置时，服务返回 `status.enabled=false`。使用入口白名单时，状态探测也会核对当前入口。

#### B. Ark 轻量 CMDB（`tuxbuddy/ark`）

- Ark 是 TuxBuddy 组织内独立部署的 CMDB，后端与内嵌控制台共用一个专属客户端，例如 `tuxbuddy-ark`。采用授权码、PKCE S256 和 HttpOnly Cookie。与 Manage 分开登记回调、保管凭据、执行退出和轮换。
- 两站使用同一 Zeus issuer。Manage 构建时设置 `VITE_ARK_CONSOLE_ORIGIN`，为已授权用户打开 `/#/sso/redirect?project_id=部门编号`。Ark 用 `ARK_MANAGE_CONSOLE_ORIGIN` 返回 Manage。片段只提示部门，不能作为授权凭据。
- 组合部署设置 `ARK_AUTHORIZATION=manage`。Ark 通过独立服务凭据向 Manage 核对经 Zeus 验证的 `iss + sub`、成员角色和资源归属。首次登录不授予权限，见[部门授权契约](../RFCs/RFC-0002-manage-ark.md#部门授权契约)。独立模式下，准入用户可维护全库，需限制 Zeus 客户端或设置 `ARK_OIDC_ALLOWED_SUBJECTS`。
- 登记和验收见[上线手册](2026-12-18-zeus-oidc-rollout-runbook.md) §2.2 与 §5.5。以下 §1.2–10 的配置、前端路由、会话存储及测试均描述 Manage。Ark 的当前接口以其 `README.md`、`docs/openapi.json` 和 `docs/kubernetes.md` 为准。

#### C. zeus 侧前提（来自 zeus 对接标准）
- code + PKCE S256、`client_secret_basic` / `client_secret_post`、RS256 id_token、discovery、endsession、back-channel logout。
- claim：`sub`（用户 ID 十进制字符串）；`profile` → `preferred_username`、`nickname`；`email` → `email`。**没有 `groups`、角色、部门 claim**（`phone_number` 只在 userinfo）。
- 身份主键 `(iss, sub)`（OIDC Core §5.7）：`sub` 是十进制用户 ID，不同 issuer/环境可能撞号。
- `post_logout_redirect_uri` 目前按客户端 `redirect_uris` 校验（zeus `auth-edge/sso/internal/logic/endsession.go`），且 zeus `ValidRedirect` 拒绝含 `#`、`\` 的地址——不能直接登记 manage 的 hash 登录页 `/#/manage/login`，必须经无 fragment 的中转端点。`backchannel_logout_uris` 要求公网 HTTPS。
- back-channel logout token：`typ=logout+jwt`、`aud=client_id`、`iss`、`iat`、`exp`、`jti`、`events`、`sid`（zeus 必发，按 RP 隔离的会话标识）；`sub` 可能缺失；**禁止 `nonce`**。
- `redirect_uri` 逐字精确匹配（含协议 / 主机 / 端口 / 路径 / 查询串）。

### 1.2 Manage 原有问题与修复记录（2026-12-18）

| # | 问题 | 证据 | 影响 |
|---|---|---|---|
| P1 | ✅ manage 前端没有 SSO 入口与回调落地 | `manage-frontend/src/pages/manage/Login.vue`、`src` 无 OIDC 引用 | manage 控制台无法使用 OIDC 登录 |
| P2 | ✅ 回调把 JWT 拼进 `#oidc_token=` | `parity/oidc.go:75` | token 进 URL / 浏览器历史；与 hash 路由冲突；cookie 模式多余暴露 |
| P3 | ✅ OIDC 不强制 cookie 模式，storage 模式无消费方 | `middleware/session.go:34`、`oidc.go` | 同一登录入口存在两种会话语义，行为不可预期 |
| P4 | state 曾存进程内 map（✅ 已解决：Q1 改 AES-256-GCM 加密 Cookie，按 state 派生 Cookie 名；一次性语义见 §5.2） | manage `app/auth/oidc.go` | 多副本 / 滚动发版回调错副本即失败；并发登录互相覆盖 |
| P5 | 回调地址曾只支持单值 | `AUTH_OIDC_REDIRECT_URL` | 已支持白名单入口，见 §3.2 |
| P6 | 回调失败时直接显示 JSON | `parity/oidc.go` | 现由回调页显示白名单错误码对应的文案 |
| P7 | ✅ 深链与回跳丢失；return_to 无校验 | `AUTH_OIDC_LOGIN_REDIRECT` 缺省 `/` | 登录后落首页，进不了原页面 |
| P8 | 同邮箱账号的身份映射过宽 | `oidc.go` | 按 `(iss, sub)` 识别，默认关闭邮箱绑定，移除管理员 claim 提权 |
| P9 | 本地退出无法结束上游登录 | `/api/v1/auth/oidc/logout` | 已增加统一退出与后端通知处理，见 §5.4 |

Manage 用 `user_sessions` 在数据库中共享会话，各副本可查询和吊销。授权上下文按 state 分开保存，回调沿用已校验的地址与站内目标。后端退出通知按 `sid` 精确吊销会话，`jti` 跨副本去重。

## 2. 目标与设计原则
### 2.1 目标
1. 两个控制台都能在登录页一键走 zeus 统一身份登录，本地账号作为回落，未启用 OIDC 时登录面零变化。
2. 配置单一口径、逐项白名单（issuer / 回调 / 回跳 / 入口 origin），Secret 只在部署 secret 中出现。
3. 跳转链授权上下文用跨副本共享密钥加密的 HttpOnly Cookie 承载（Q1），回调落地不再把 token 放 URL，支持多副本与深链回跳。
4. 错误可读、可定位：统一错误码 + 前端文案；原始细节只进服务端日志。
5. 身份映射收紧到 `(iss, sub)`：不按未验证 email 自动绑定、不凭 claim 自动升超管。
6. 登出链闭环：本地登出、RP 发起登出（无 fragment 中转）、zeus back-channel 按 `sid` 精确吊销三件套。

### 2.2 设计原则
- **授权上下文由加密 Cookie 持有**：state 与 redirect_uri 绑定、回调即清除 Cookie（浏览器侧单次）+ IdP 授权码一次性；不设服务端 state 记录，回调不信任 query 里的任何绑定值。
- **凭据不上 URL**：JWT / secret 不进查询串或 fragment。
- **显式失败**：OIDC 配置不完整、存储不可用、会话模式不匹配 → 关闭入口并明确日志，不半开。
- **渐进兼容**：本地账号登录、storage 模式（非 OIDC 路径）保持现状。

## 3. 配置设计

### 3.1 Manage 配置

| 含义 | manage-service（env） | 统一口径 |
|---|---|---|
| 总开关 | `AUTH_OIDC_ENABLED` | 显式开关优先；未启用 = 入口不渲染 |
| issuer | `AUTH_OIDC_ISSUER_URL` | zeus 对外地址（与 discovery 中 issuer 逐字一致） |
| client_id | `AUTH_OIDC_CLIENT_ID` | 每应用每环境独立（见 §3.3） |
| client_secret | `AUTH_OIDC_CLIENT_SECRET`（仅 env） | 不进 git / yaml；见 §3.3 |
| redirect_uri | `AUTH_OIDC_REDIRECT_URL` / `AUTH_OIDC_PUBLIC_ORIGINS` | 显式 `REDIRECT_URL` 最高优先；否则请求 origin 命中 `PUBLIC_ORIGINS` 白名单才推导回调地址（§3.2，已落地） |
| 允许入口 origin | **新增** `AUTH_OIDC_PUBLIC_ORIGINS` | 逗号分隔 origin；与 zeus 回调白名单一一对应 |
| scopes | `AUTH_OIDC_SCOPES`（缺省 `openid,profile,email`） | 固定 `openid profile email`；不请求 phone |
| 账号/显示名 claim | `AUTH_OIDC_EMAIL_CLAIM` | email 用 `email`；显示名 `preferred_username` → `nickname` → email local-part → `oidc-<sub>` |
| email 自动绑定 | **新增** `AUTH_OIDC_LINK_BY_EMAIL`（缺省 false） | 仅显式开启允许；超管 / 已绑他 sub / 禁用账号一律拒绝 |
| 默认落地 | `AUTH_OIDC_LOGIN_REDIRECT`（保留作缺省） | 有合法 return_to 用 return_to，否则用缺省 |
| 回跳白名单（return_to） | 站内相对路径（以 `/` 开头、非 `//`） | 服务端校验，非法丢弃回落缺省 |
| 登出后回跳 | `AUTH_OIDC_POST_LOGOUT_REDIRECT`（缺省从固定回调或命中白名单的请求入口同源推导 `<origin>/api/v1/auth/oidc/logout/callback`） | 向 zeus 登记的 `post_logout_redirect_uri` 为无 fragment 中转端点；校验 logout state 后本地 302 `/#/manage/login`（manage 已落地） |
| back-channel 端点 | `/api/v1/auth/oidc/backchannel-logout`（已有，按 sid 精确吊销） | 公网 HTTPS 可达（zeus 要求） |
| 会话模式 | OIDC 要求 `AUTH_COOKIE_ENABLED=true`（已落地：关闭时 `OIDCEnabled=false` + 配置告警）；manage-frontend 需以 `VITE_AUTH_MODE=cookie` 构建 | manage：非 cookie 则 OIDC 不可用；`.env.release` 已是 cookie，`.env.development` 为 storage 需显式覆盖 |
| 管理员/角色 | `AUTH_OIDC_ADMIN_CLAIM(_VALUE)` **已移除** | zeus 无角色/groups claim；不按 claim 提权，角色在 TuxBuddy 控制台管理 |

### 3.2 redirect_uri 与多入口
TuxBuddy 同一份产物常经多个入口访问（节点 IP:port 或统一域名），而 zeus 的 `redirect_uri` 是**逐字精确匹配**的白名单。规则：

1. 若配置了 `AUTH_OIDC_REDIRECT_URL`，它是唯一的回调地址（单入口 / 统一域名形态推荐使用）。
2. 否则使用 `*_OIDC_PUBLIC_ORIGINS`：`/login` 时取请求 origin（`X-Forwarded-Proto` 优先，回退请求 scheme；Host 取请求 Host），命中白名单才作为 `redirect_uri`；未命中 → 不发起跳转，返回 `400` 并记录 `redirect_origin_not_allowed` 日志。
3. 选定的 `redirect_uri` 写入 state 上下文；回调换票**只用 state 里保存的值**（不重算，避免代理/主机差异失配）。
4. 白名单必须与 zeus 客户端 `redirect_uris` 一一对应（`<origin>/api/v1/auth/oidc/callback`）。推荐生产收敛到单一 HTTPS origin，此时白名单只剩 1 条。

### 3.3 Manage 的 Zeus 客户端登记清单

| 项 | manage |
|---|---|
| `client_id` | `tuxbuddy-manage` |
| 名称 | TuxBuddy 控制台 |
| `redirect_uris` | `<origin>/api/v1/auth/oidc/callback` + `<origin>/api/v1/auth/oidc/logout/callback`（白名单每个 origin 各一条；zeus 暂按 `redirect_uris` 校验 `post_logout_redirect_uri`） |
| `post_logout_redirect_uri` | `<origin>/api/v1/auth/oidc/logout/callback`（无 fragment 中转端点；**不得**直接登记 `/#/manage/login`，zeus `ValidRedirect` 拒绝 `#`） |
| `backchannel_logout_uri` | `<origin>/api/v1/auth/oidc/backchannel-logout`（HTTPS） |
| scopes | `openid profile email` |
| PKCE | 必须 S256 |
| client_secret | 32–256 字节随机（`openssl rand -hex 32`），仅存部署 secret |

- **每应用独立客户端**：吊销 / 审计 / 轮换互不影响；不给一个 client 混挂多个应用的回调。
- **post_logout 现状**：zeus 当前把 `post_logout_redirect_uri` 按 `redirect_uris` 校验，过渡期把登出中转 URI 也加入 `redirect_uris`；zeus 侧如新增独立 `post_logout_redirect_uris` 字段则迁移（见 §10 依赖）。zeus `ValidRedirect` 明确拒绝含 `#`/`\` 的地址，hash 路由登录页只能作为中转后的本地 302 目标，不能作为登记值。
- **secret 轮换**：zeus 侧生成新 secret → 更新 TuxBuddy 部署 env/Secret → 滚动重启 → 旧 secret 失效；客户端 secret 失败锁定 5 次/15 分钟，轮换窗口内避免用错值探测。
- **issuer 与 discovery 可达**：TuxBuddy 服务端（非浏览器）必须能访问 `<issuer>/.well-known/openid-configuration`、JWKS、token 端点；反向代理形态下 issuer 必须与用户访问的 origin 同源一致。

### 3.4 需要废弃 / 调整的配置
- manage：`AUTH_OIDC_ADMIN_CLAIM` / `AUTH_OIDC_ADMIN_CLAIM_VALUE` 已移除（不再解析，不按 claim 提权）；`AUTH_OIDC_LINK_BY_EMAIL`（缺省 false）已落地；`AUTH_OIDC_POST_LOGOUT_REDIRECT`、`AUTH_OIDC_PUBLIC_ORIGINS` 已落地；`AUTH_OIDC_ENABLED=true` 且 `AUTH_COOKIE_ENABLED=false` → `OIDCEnabled=false`（`status.enabled=false`）+ 配置告警已落地；manage-frontend OIDC 需要 `VITE_AUTH_MODE=cookie` 构建（`.env.release` 已是 cookie，`.env.development` 默认 storage 需覆盖）。

## 4. 登录页面与 SSO 过渡页设计

### 4.1 Manage 登录页的信息层级

- 当 `GET /api/v1/auth/oidc/status` 返回 `enabled=true` 时显示「统一身份登录（SSO）」，下方保留本地账号密码表单。
- OIDC 关闭 / status 探测失败：不渲染 SSO 区块与分隔线，登录面与旧版完全一致（本地登录零影响）。
- 登录页旧 `?sso_error=<code>` 横幅保留作兼容兜底；新流程错误由回调页承接。

### 4.2 独立 SSO 发起过渡页与回调落地页

- **发起过渡页**：点击 SSO 先进入全屏过渡页（manage `/#/manage/sso/redirect?redirect=…`），展示品牌 + spinner +「正在前往统一身份登录 / 即将跳转到企业统一身份认证平台，请稍候…」+「取消，改用本地账号」；约 250ms 后整页跳 `/api/v1/auth/oidc/login`（带 `redirect` / `return_to`）。取消回到登录页并保留深链 / 打开本地登录弹框。
- 回调落地页 `/#/manage/sso/callback` 负责恢复会话或展示失败状态。
  - working：spinner +「正在完成统一身份登录」+「正在确认身份并建立会话，请稍候…」；
  - success：成功图标 +「登录成功」+「正在进入控制台…」，约 350ms 后进入 `redirect`/`return_to`（非法/缺失回落默认落地）；
  - error：错误图标 +「统一身份登录未完成」+ 白名单错误码文案（§4.4）+ 小字错误码 + 主按钮「重新使用统一身份登录」（保留 redirect/return_to）/ 次按钮「使用本地账号登录」；
  - 可访问性：working/success 用 `role=status`，error 用 `role=alert` + `aria-live=assertive`；支持 `prefers-reduced-motion`；窄屏卡片自适应。
- 复用 Manage 登录页背景、TuxBuddy 标志和登录卡片。

### 4.3 manage 控制台登录页（`/#/manage/login`）
- **status 探测**：onMounted 调 `GET /api/v1/auth/oidc/status`；返回前不渲染 SSO 按钮（防闪现）；失败静默禁用。
- **点击**：进入 `/#/manage/sso/redirect`（保留 `redirect` 站内路径如 `/manage/instances/1?tab=overview`，不含域名）。
- **成功态**：后端种 Cookie 后 302 `/#/manage/sso/callback?redirect=<return_to 或 AUTH_OIDC_LOGIN_REDIRECT>`；回调页 `restoreSession({redirectOnFail:false})`（`/api/v1/auth/me`）恢复用户后 `router.replace(redirect)`；与本地登录一致执行 `resetProjectScope()` 语义。
- **错误态**：302 `/#/manage/sso/callback?sso_error=<code>` → 回调页错误态（原始细节仅服务端日志）。
- **深链保留**：`redirectToLogin()` 跳登录页时把当前 `#/manage/...` 路径作为 `redirect` 带上；本地登录与 SSO 登录均回原页。
- 已登录 zeus 会话时 authorize 直接发码，用户无感返回（符合预期）。

### 4.4 统一错误码（URL 只带 code）

| code | 触发 | 建议文案 |
|---|---|---|
| `sso_disabled` | OIDC 未启用 / 配置不完整 | 统一身份登录未启用，请使用本地账号 |
| `state_invalid` | state 缺失 / 过期 / 不一致 / 篡改（Cookie 解封失败、密钥不一致） | 登录请求已过期或无效，请重新登录 |
| `idp_error` | IdP 回调带 `error`（如 `access_denied`） | 统一身份认证未完成（拒绝 / 取消），请重试 |
| `exchange_failed` | code 换票失败（code 失效/重放 / PKCE / 客户端凭据错） | 统一身份校验失败，请重新登录；持续失败请联系管理员 |
| `id_token_invalid` | 验签 / iss / aud / exp / nonce 失败 | 统一身份返回的凭据无效 |
| `provider_unavailable` | discovery / JWKS / token 端点不可达 | 统一身份服务暂时不可用，请稍后再试 |
| `account_disabled` | 本地账号被禁用 | 账号已停用，请联系管理员 |
| `account_link_denied` | 首次登录不允许自动绑定 | 该统一身份尚未绑定本地账号，请联系管理员 |
| `internal_error` | 其他（如会话签发 / 存储故障） | 登录失败，请稍后再试 |

- 原始错误详情（含 IdP 返回）只写服务端日志（warn/error + `request_id`、`client_id`、`sub` 如有），不返回浏览器、不进 URL。
- **重复回调语义**：保留原 state Cookie 重放同一回调时，state 解封与 query 比对可能通过，但 IdP 授权码一次性拒绝换票 → 返回 `exchange_failed`；**不会建立新会话**。若要求重放在 state 阶段即返回 `state_invalid`，需引入服务端（共享）state 消费记录，与 Q1（无服务端 state 记录）冲突，不采用。

## 5. 跳转链设计

### 5.1 目标时序

```
浏览器(控制台)            manage-service                         zeus(OP)
  │ 打开深链 /#/manage/xxx      │                                     │
  │ 未登录 → 登录页 ?redirect=…  │                                     │
  │ 点击「统一身份登录(SSO)」     │                                     │
  │ GET /auth/oidc/login?redirect=… ───▶│ 校验 origin 白名单          │
  │                                     │ 生成 state/nonce/verifier   │
  │                                     │ 加密写入 state Cookie(Q1)   │
  │◀── 302 zeus /api/v1/sso/authorize?client_id=…&redirect_uri=…&scope=openid%20profile%20email&state=…&nonce=…&code_challenge=…&code_challenge_method=S256
  │ GET zeus authorize ───────────────────────────────────────────────▶│
  │   （无 zeus 会话 → zeus 登录页 → 登录 → 回 authorize 发码；有会话直接发码）
  │◀── 302 <redirect_uri>?code=…&state=… ──────────────────────────────┤
  │ GET /api/v1/auth/oidc/callback?code=…&state=… ───▶│ 解封校验 state Cookie（并清除）│
  │                                     │ POST /api/v1/sso/oidc/token ───────▶│
  │                                     │   (client 凭据 + code + code_verifier)
  │                                     │◀── id_token + access_token ────────┤
  │                                     │ 验签/iss/aud/exp/nonce → 映射用户    │
  │                                     │ 在共享数据库建立 Cookie 会话
  │◀── 302 /#/manage/sso/callback?redirect=…（URL 中无令牌） ────────│
  │ GET /api/v1/auth/me（Cookie）恢复身份后进入站内目标              │
```

### 5.2 授权上下文（state）与多副本
- 上下文内容：`state`、`nonce`、`verifier`（PKCE）、`redirect_uri`（登录时选定）、`return_to`（校验后的站内路径）、`created_at`。回调换票只用 state 内 `redirect_uri`，成功回跳用 state 内 `return_to`（非法丢弃回落缺省落地）。
- 存储（**已移除进程内 map；Q1 定案：B 加密 Cookie**）：
  - **采用 B（AES-256-GCM 加密 Cookie）**：HttpOnly + SameSite=Lax + Secure(按请求 scheme) + `Path=/api/v1/auth/oidc`，TTL 10 分钟；Cookie 名按 state 派生：`manage_oidc_state_<sha256(state) 前 8 字节 hex>`（兼容旧固定名 `manage_oidc_state` 读取与清理）；内容为上述字段的密文（AAD 做域分隔）。回调按 query `state` 定位对应 Cookie、解封、TTL 校验、与 query `state` 恒定时间比对，并清除该 flow 的 Cookie。
  - Manage 的 Redis 为可选依赖，授权上下文使用各副本共享密钥保护的 Cookie，避免引入新的存储依赖。
  - 密钥派生：`SHA-256(域分隔串 || 共享密钥)` → AES-256-GCM；密钥轮换后在途 state 立即失效（重登即可）。
- **并发登录策略**：同浏览器多标签页同时登录时各自生成独立 state 与独立 Cookie 名，互不覆盖；旧标签页回调只清除自己的 Cookie，不会清掉新登录的 state。若两标签页均完成回调，后完成者建立/覆盖当前浏览器会话（以最后一次成功登录为准）。
- **一次性语义（已按实现修正）**：回调即清除该 flow 的 state Cookie（浏览器侧单次）+ IdP 授权码一次性（重放同一 `code` 换票失败）；无服务端 state 记录。缺失 / 过期 / 篡改 / state 不一致 / 密钥不一致 → `state_invalid`；**保留原 Cookie 重放同一回调** → state 校验通过但换票被 IdP 拒绝 → `exchange_failed`，且**不能建立新会话**。严格「state 服务端单次消费」需共享消费记录，与 Q1 不选共享 state 存储的定案冲突，不采用；验收以「重复回调不能建立新会话」为准。
- 回调只用 state 中的 `redirect_uri` 与 `return_to`，忽略 query 中任何额外绑定参数；拒绝重复参数（`state`、`code` 出现多次 → 错误码）。

### 5.3 回调落地与凭据传递
- **manage（唯一支持形态：cookie 会话）**：
  - 回调校验并清除 state Cookie，换票验签并映射用户。通过 `IssueSessionCookies` 创建数据库会话，失败时不返回成功。各副本共享 `user_sessions`。
  - 成功时跳到 `/#/manage/sso/callback?redirect=<站内目标>`。过渡页恢复会话，再进入深链或默认的 `/manage/workbench`。失败时跳到同一过渡页并带上 `sso_error`。storage 构建隐藏 SSO 登录和统一退出入口，直接访问过渡页时返回本地登录页。
- 回调失败时通过 `sso_error=<code>` 给出受控错误码，前端显示 §4.4 中的对应文案。

### 5.4 登出链
- 本地退出通过 `POST /api/v1/auth/logout` 吊销数据库会话并清除 Cookie。
- **统一退出**　Manage 的 OIDC 用户从本站顶层访问 `GET /api/v1/auth/oidc/logout`。Ark 用户发起 `POST /api/v1/auth/logout`，携带 `X-Ark-Request: 1`。两者均先吊销本站对应会话，将随机 state 保存在 HttpOnly Cookie 中，再由浏览器访问 Zeus 的 `end_session_endpoint`。
  `?client_id=<client_id>&post_logout_redirect_uri=<登出中转端点>&state=<随机>`
  - `post_logout_redirect_uri` 必须是无 fragment 的 `<origin>/api/v1/auth/oidc/logout/callback`（由 `AUTH_OIDC_POST_LOGOUT_REDIRECT` 显式配置，缺省从固定回调或白名单入口同源推导；配置含 `#`/`\` 直接拒绝——zeus `ValidRedirect` 不接受 fragment，不能登记 `/#/manage/login`）。过渡期该地址同时加入 zeus 客户端 `redirect_uris`。
  - Zeus 销毁当前 SSO 会话并返回发起端。发起端验证唯一的 `state` 并消费退出 Cookie。迟到的回调不能删除随后签发的新会话。
  - 配置 `ARK_LOGOUT_KEY` 后，发起端把绑定 issuer、目标、用户摘要和签发时间的加密票据保存在该 Cookie 中。完成 Zeus 回调后仅重定向到固定对端的 `GET /api/v1/auth/oidc/logout/peer?state=…`。票据限两分钟且只能使用一次，日志省略查询串。
  - Zeus 给不同客户端的 `sid` 不同。对端收到自己的浏览器 Cookie 后检查相同身份和签发时间，只处理该浏览器在退出前已建立的 OIDC 会话。口令会话、其他设备和后续新登录均保留。最后回到发起端登录页。未配置联动密钥时仅退出本站和 Zeus。
  - 两个控制台在重新获得焦点和可见期间复核会话，Manage 的状态查询不续期。中止浏览器跳转或直接在 Zeus 退出时，对端需要独立退出或收到可验证的后端通知。
  - 当前不保存 IdP `id_token`，因此不带 `id_token_hint`；若后续保存 `id_token_hint`，必须按 zeus 对接标准 §4.3 改用 **POST 表单**提交，禁止把 JWT 放进 URL。
- **Back-channel（zeus 主动推）**。Manage 将通知 `jti` 去重和数据库会话吊销放在同一事务中。失败时返回错误并回滚，任意副本都能重试同一条有效通知。Manage 在提交成功后更新 JWT 吊销缓存。
  - manage（已落地）：`POST /api/v1/auth/oidc/backchannel-logout`；校验 `typ=logout+jwt`、RS256 签名、`iss`、`aud` 含本 `client_id`、`exp`/`iat`、`events` 含 backchannel-logout、`jti` 非空且跨副本去重（`oidc_logout_jtis` 表，重放幂等无副作用）、`nonce` 必须不存在。吊销按 `sid` 精确匹配 `user_sessions`（`source=oidc AND oidc_issuer=iss AND oidc_sid=sid`）并联动吊销该会话登录时签发的 JWT（`token_jti`）；其他设备 OIDC 会话与本地口令会话保留。仅当 logout token 缺 `sid` 时按 `(iss, sub)` 降级吊销该用户的 OIDC 会话（仍保留本地口令会话）。未知会话幂等成功。
  - 部署依赖：zeus 的 `backchannel_logout_uris` 要求公网 HTTPS ⇒ TuxBuddy 入口必须 HTTPS 可达（见 §10）。
- 前端 401 兜底不变：会话被 back-channel 吊销后下一次请求 401 → 跳登录页。

### 5.5 跳转终止态矩阵

| 场景 | 行为 |
|---|---|
| `status.enabled=false` / 探测失败 | 登录页不渲染 SSO 按钮（本地登录零变化） |
| IdP 回调带 `error=`（如 `access_denied`、`login_required`） | 302 SSO 回调页 `?sso_error=idp_error`（不换票） |
| `state` 缺失 / 过期 / 不一致 / Cookie 篡改 | 302 SSO 回调页 `?sso_error=state_invalid` |
| 重复回调（保留原 Cookie 重放同一 `code`/`state`） | 换票被 IdP 拒绝 → 302 SSO 回调页 `?sso_error=exchange_failed`，**不建立新会话** |
| `code` 缺失 / 重复参数 | 302 SSO 回调页 `?sso_error=exchange_failed` |
| code 换票失败（失效/重放）/ PKCE 不匹配 / 客户端凭据错 | 记录日志（不含 secret/code），302 SSO 回调页 `?sso_error=exchange_failed` |
| 同浏览器并发登录（多标签页） | 各自独立 state Cookie，互不覆盖；后完成者建立/覆盖当前会话 |
| 登出中转 callback：logout state 缺失 / 不一致 | 4xx（JSON 错误），不清本地会话；Cookie 仍单次清除 |
| 登出中转 callback：logout state 匹配 | 302 `/#/manage/login`，清本地会话与 logout state Cookie |
| id_token 验签 / iss / aud / exp / nonce 失败 | 302 SSO 回调页 `?sso_error=id_token_invalid` |
| discovery / JWKS / token 端点超时不可达 | 302 SSO 回调页 `?sso_error=provider_unavailable` |
| 用户 `status != active` | 302 SSO 回调页 `?sso_error=account_disabled` |
| 首次登录且不允许自动绑定 | 302 SSO 回调页 `?sso_error=account_link_denied` |
| `return_to` 非法（非 `/` 开头 / `//` / 含控制字符） | 丢弃非法值，回落缺省落地页 |
| 请求 origin 不在 `PUBLIC_ORIGINS` | 400（不发起跳转），记录 `redirect_origin_not_allowed` |
| OIDC 启用但 cookie 模式关闭（manage） | OIDC 不启用 + 配置错误日志 |
| state Cookie 缺失 / 篡改 / 过期 / 密钥不一致（副本间密钥漂移） | 302 SSO 回调页 `?sso_error=state_invalid`（fail-closed，不降级） |
| back-channel logout_token 非法（缺 typ/aud/iat/jti/events、含 nonce、签名/iss/exp 错） | 400/401 拒绝，无副作用 |
| back-channel logout_token 重放（同 jti） | 幂等成功（200），不再执行吊销副作用 |
| back-channel logout_token 的 sid 无匹配会话 | 幂等成功（200，不误踢其他会话） |

### 5.6 身份映射契约
- **主键 `(iss, sub)`（已落地）**：身份主键是 issuer + subject（OIDC Core §5.7）；不同 issuer 下相同 `sub` 视为不同身份，不得关联已有账号。id_token 验签 + iss/aud/exp/nonce 校验保留。
  - manage：`users` 新增可空 `oidc_issuer`，与可空 `oidc_sub` 建联合唯一索引 `uk_user_oidc_identity(oidc_issuer, oidc_sub)`；未绑定两列为 NULL。查询/绑定/back-channel 全部按 `(issuer, sub)`。
  - **存量数据迁移**：manage `RepairData.backfillUserOIDCIssuer` 把旧模型空串 `oidc_sub=''` 归一为 NULL；旧非唯一索引下的重复 `sub` 保留最早一行、其余解除绑定并记日志；按 `AUTH_OIDC_ISSUER_URL` 回填 `oidc_issuer`（未配置 issuer 时跳过并告警，需带配置执行迁移/重启补齐）。上述回填适用于单 issuer 部署。
- **首次登录（Q2 已定案）**：默认 **JIT 建普通用户**（manage：随机 bcrypt 口令不可本地登录）。**不按 email 自动绑定已有本地账号**（zeus 不声明 email 已验证，manage 原先 email 匹配即绑定并可被 claim 升超管 ⇒ 接管面；现已收口）：
  - manage：`upsertOIDCUser` 第 2 步配置门控 `AUTH_OIDC_LINK_BY_EMAIL`（**缺省 false**）；开启时也只允许绑定普通 active 且未绑定的账号——超管、已绑其他身份、禁用账号一律拒绝；绑定走条件更新 `WHERE id=? AND oidc_sub IS NULL AND is_super_admin=false AND status=active`（防并发覆盖，0 行时按身份回读）。JIT 建号撞唯一索引时回读同身份（并发首登幂等）。`AUTH_OIDC_ADMIN_CLAIM(_VALUE)` 不再解析（不按 claim 提权）。
  - 需要绑定的存量账号由管理员在控制台显式绑定 `sub`（或显式开启 link_by_email）。
  - 禁用账号禁止登录，JIT 不重新创建同一身份。
- 首个超管使用本地初始化账号。后续角色由管理员在 Manage 控制台分配。
- **新用户资料**优先读取 `preferred_username`，其次取 `nickname`。两者均缺失时，用户名沿用邮箱或 `oidc-<sub 前 12 位>`，显示名依次尝试 `name`、邮箱前缀和用户名。重复登录不改现有用户名。
- **禁用账号**：`status != active` → 拒绝（`account_disabled`），JIT 不重建、不重新激活。
- **会话身份元数据**：OIDC 登录建立的服务端会话记录 `source=oidc`、`oidc_issuer`、`oidc_sub`、`oidc_sid`、`token_jti`；back-channel 按 `(issuer, sid)` 精确命中并吊销。

## 6. 接口与改动清单

### 6.1 manage-service

| 端点 / 文件 | 变更 |
|---|---|
| `GET /api/v1/auth/oidc/status` | 返回当前站点可用性及 `session_source`，取值为 `none`、`password` 或 `oidc`。不延长空闲时间 |
| `GET /api/v1/auth/oidc/login` | ✅ state/nonce/PKCE 加密进按 state 派生的 HttpOnly Cookie；接收 `redirect`（站内路径校验后存 `return_to`）；按 §3.2 选 `redirect_uri` 存入 state |
| `GET /api/v1/auth/oidc/callback` | ✅ 按 state 定位/解封/清除 Cookie → 换票验签（redirect_uri 用 state 内值）→ 按 `(iss, sub)` 映射用户 → DB Cookie 会话（带 OIDC 元数据，写库失败 fail-closed）→ 302 `/#/manage/sso/callback?redirect=<return_to 或 AUTH_OIDC_LOGIN_REDIRECT>`（无 fragment token）；拒绝重复 `state`/`code`；失败 302 `/#/manage/sso/callback?sso_error=<code>`（state 已验真时保留合法 `redirect`）；IdP `error` → `idp_error` |
| `GET /api/v1/auth/oidc/logout` | ✅ 新增：清本地会话（DB 会话 + Cookie + Bearer）→ 生成 logout state Cookie → 302 zeus `end_session_endpoint`（`client_id` + 无 fragment `post_logout_redirect_uri` + `state`） |
| `GET /api/v1/auth/oidc/logout/callback` | 核对退出 state 并消费退出 Cookie，根据配置访问 Ark 或回到 Manage 登录页 |
| `GET /api/v1/auth/oidc/logout/peer` | 接收另一端发起的单次退出，使用本站会话及固定回跳源 |
| `POST /internal/v1/ark/access` | 仅供 Ark 后端查询已有绑定、部门角色和资源归属 |
| `POST /api/v1/auth/oidc/backchannel-logout` | ✅ 收紧 `typ=logout+jwt`、`aud` 含本 `client_id`、`iat/exp`、`events`、`jti` 非空 + 跨副本去重（`oidc_logout_jtis`）、禁 `nonce`；按 `sid` 精确吊销 OIDC 会话及其 JWT（缺 sid 时按 `(iss, sub)` 降级，保留本地口令会话） |
| `internal/conf/config.go` | ✅ 已落地：`AUTH_OIDC_LINK_BY_EMAIL`（缺省 false）、`AUTH_OIDC_POST_LOGOUT_REDIRECT`、`AUTH_OIDC_PUBLIC_ORIGINS`、`AUTH_OIDC_LOGIN_REDIRECT` 缺省 `/manage/workbench`、移除 admin claim |
| `internal/app/auth/oidc.go` | ✅ state 改 AES-256-GCM 加密 Cookie（Q1）+ 按 state 派生 Cookie 名 + 存 `redirect_uri`/`return_to`；身份映射 `(iss, sub)`（Q2）；origin 白名单 `resolveRedirectURI`；error code 映射（`oidc_errors.go`）；back-channel 校验/按 sid 吊销；OIDC 强制 cookie |
| `internal/app/auth/oidc_logout.go` | ✅ 新增：登出中转（discovery `end_session_endpoint`、post_logout 无 fragment 校验、logout state 校验） |
| `internal/app/auth/session.go` + `repo/db/dao/session.go` + `model/user_session.go` | ✅ 会话改数据库共享存储；记录 `source/iss/sub/sid/token_jti`；`RevokeSessionsByOIDCSID` / `RevokeSessionsByOIDCIdentity` 精确吊销；过期清扫/滑动续期 |
| `internal/repo/db/model/user.go` + `migrate.go` | ✅ 新增 `oidc_issuer` 与联合唯一索引 `uk_user_oidc_identity(oidc_issuer, oidc_sub)`（两列可空）；`RepairData.backfillUserOIDCIssuer` 存量归一/去重/回填；新增 `user_sessions`、`oidc_logout_jtis` 表 |
| `internal/transport/http/parity/oidc.go` | ✅ 回调带 OIDC 会话元数据、会话签发失败 fail-closed；回调无 fragment token / 错误码 302 / 去重复参数 / IdP error；✅ 登出中转端点 |
| `internal/transport/http/middleware/session.go` | ✅ `IssueSessionCookies` 透传会话元数据并返回错误（fail-closed） |

### 6.2 manage-frontend
- ✅ `src/pages/manage/Login.vue`：SSO 主按钮（`oidcStatus()` 判据，返回前不渲染）+ 副文案 + 分隔线「或使用本地账号」+ 本地表单（本地登录按钮在 SSO 启用时降为次按钮）+ 旧 `sso_error` 横幅兼容。
- ✅ 新增 `SsoShell.vue` / `SsoRedirect.vue` / `SsoCallback.vue` 与路由 `/manage/sso/redirect`、`/manage/sso/callback`：发起过渡页 250ms 跳转/取消回本地登录；回调页恢复会话、成功提示与失败错误态（重试/本地登录）。
- `src/manage/api/account.ts` 提供 `oidcStatus()` 和 `oidcLogoutUrl()`。`ManageLayout.vue` 按会话来源展示「统一退出」或「退出登录」。
- ✅ `src/manage/auth.ts`：`redirectToLogin()` 携带当前深链；`restoreSession({redirectOnFail:false})` 供回调页自行展示错误。`src/manage/oidc.ts` 统一错误码文案/`return_to` 校验/SSO 路由与地址。
- **构建前置**：OIDC 依赖 Cookie 会话恢复登录态，manage-frontend 必须以 `VITE_AUTH_MODE=cookie` 构建（`.env.release` 已是 cookie；`.env.development` 默认 storage，仅开后端 Cookie 时 storage 构建无法恢复 OIDC 登录）。
- ✅ 测试：`src/manage/oidc.test.ts`、`auth.test.ts`、`SsoPages.test.ts`（过渡页/回调页状态与操作）通过；`typecheck` 通过。

### 6.3 部署与文档
- `manage` 部署示例（k8s / compose）补 `AUTH_OIDC_*` 与 secret 挂载说明；`manage-frontend` 无需新增构建变量。
- ✅ zeus 客户端登记清单（§3.3）、部署配置、迁移与验收已落成 runbook：[2026-12-18-zeus-oidc-rollout-runbook.md](2026-12-18-zeus-oidc-rollout-runbook.md)。
- ✅ 部署配置示例已同步：manage-service `configs/nacos-config.yaml.example`、manage `configs/manage-service.yaml` / Helm `values.yaml`+`secret.yaml`+`deployment` / `docker/.env.example`+`compose.yaml` / `service-dist/configs/config.yaml.example` / `docs/config.md`+`deploy-docker.md`+`deploy-k8s.md`；manage-service YAML `auth.oidc.*` 接线补齐（此前仅 env 生效）并加配置单测。

## 7. 分期实施

### P0（正确性与安全底线，可上线）
1. ✅ state 存储外置（AES-256-GCM 加密 Cookie；Manage 已移除进程内 map；按 state 派生 Cookie 名隔离并发登录）。
2. ✅ manage 会话改数据库共享存储（`user_sessions`，多副本校验/吊销一致）。
3. ✅ 身份主键 `(iss, sub)` 联合唯一 + 存量迁移。
4. ✅ 身份映射收紧：email 自动绑定缺省关；不做 admin claim 升超管。
5. ✅ 从固定回调或白名单入口确定 `redirect_uri` 并存入 state。回调时复用已保存的地址。
6. ✅ manage 回调去 `#oidc_token`、**OIDC 强制 cookie 模式**（cookie 关闭即 OIDC 禁用 + 告警）；错误码 302；`return_to` 深链。
7. ✅ manage 登录页 SSO 入口（status 驱动）+ 错误横幅 + 深链保留（前端需 `VITE_AUTH_MODE=cookie`）。
8. ✅ 测试：manage-service 单测（多副本会话、身份 `(iss,sub)`、back-channel sid/校验、登出中转、state Cookie、origin 白名单/return_to/错误码、cookie 关）与 manage-frontend 单测/typecheck 已绿。

### P1（Manage 登出与验收）
1. ✅ manage back-channel 校验收紧（`typ/aud/iat/exp/jti/nonce/events`，按 sid 精确吊销 + jti 跨副本去重）；✅「统一退出」经无 fragment 中转端点（`/oidc/logout` + `/oidc/logout/callback`）。
2. ✅ zeus 登记清单与部署示例落地（含登出中转端点登记 `redirect_uris`）——见 [runbook](2026-12-18-zeus-oidc-rollout-runbook.md)；✅ 2026-12-18 本地真实 zeus 栈联调通过（Manage 授权码 + PKCE、回调落地、回调重放拒绝、登出中转/服务端吊销）；✅ 2026-12-18 k3s43 zeus HTTPS 环境验收通过（真实 zeus back-channel 公网 IP 入口投递按 sid 吊销、manage 双副本跨副本会话/吊销、Playwright 浏览器页面 E2E、TLS 反向代理头修正，详见 runbook §9）。

### 后续
- 如 zeus 侧提供 groups / 角色 claim，再做组织/团队同步（当前明确不做）。

## 8. 验收清单
1. **零影响**：OIDC 未启用时，两控制台登录页与本地登录行为逐像素/逐接口不变（`status.enabled=false`）。
2. **manage 入口**：启用后 `/#/manage/login` 以「统一身份登录（SSO）」为主入口（分隔线下方保留本地账号表单）；点击先进入 `/#/manage/sso/redirect` 过渡页再 302 到 zeus authorize（带 PKCE `code_challenge_method=S256`、`scope=openid profile email`、`state`、`nonce`）；取消可回登录页。
3. **多副本与 state**：副本 A 发起 login，回调打到副本 B 成功；副本 A 创建的服务端会话副本 B 可校验、任一副本吊销全副本立即拒绝；**重复回调不能建立新会话**（保留原 Cookie 重放同一授权码 → IdP 拒绝换票 `exchange_failed`；服务端不要求 state 严格单次消费）；同浏览器并发登录各自独立 state Cookie 互不覆盖。
4. **回调落地**：成功后 302 到 SSO 回调过渡页（manage `/#/manage/sso/callback?redirect=…`），URL 不含 token；过渡页显示「正在完成统一身份登录→登录成功」并进入原深链；失败落到同一回调页显示中文错误文案 + 重试/本地登录按钮。
5. **错误路径**：zeus 拒绝（`access_denied`）、state 过期、Provider 不可达、账号禁用、origin 不在白名单 → 对应错误码/400，前端出现可读文案，日志有细节。
6. **cookie 约束**：`AUTH_OIDC_ENABLED=true` + `AUTH_COOKIE_ENABLED=false` → `status.enabled=false` + 配置错误日志；本地登录正常；manage-frontend 以 `VITE_AUTH_MODE=cookie` 构建。
7. **身份**：身份主键为 `(iss, sub)`——不同 issuer 下相同 sub 不关联已有账号；首次登录建普通用户；不因 email 相同自动接管已有（尤其超管）账号；不因任何 claim 自动升超管；禁用用户被拒且不被 JIT 重建。
8. **登出**　从两站各发起一次，核对 state、对端回调、两站旧 Cookie 返回 401 和 Zeus 再次要求登录。验证回放、错位身份和过期票据不能影响新登录、口令账号和其他设备。独立的后端通知仍须验证签名和去重，优先按 `sid` 吊销。
9. **回归**：`go test ./internal/app/auth/... ./internal/transport/http/parity/...`、manage-frontend vitest全绿；组织仓 `python3 scripts/check-docs.py` 通过。

## 9. 设计决定

| # | 事项 | 建议 | 影响 |
|---|---|---|---|
| Q1 | Manage 登录请求的状态 | 加密 Cookie 保存本次授权上下文，按 state 区分并发请求。正式会话与吊销记录由数据库持久化 | 多副本共享会话，Redis 可选 |
| Q2 | 首次登录 | 默认创建普通用户，按 `(iss, sub)` 识别。默认关闭同邮箱绑定，禁止通过 claim 提权或绕过禁用状态 | 已实现 |
| Q3 | 当前接入应用 | 两站分别登记客户端。组合部署中 Ark 逐次核对 Manage 当前授权 | 见上线手册 `5.5 |
| Q4 | 统一入口：是否收敛为单一 HTTPS 域名 / 入口 | **已定案：生产统一收敛单一 HTTPS 域名/入口**（Manage 使用一个 HTTPS origin；`redirect_uris`/`post_logout_redirect_uri`/`backchannel_logout_uris` 按该 origin 登记）；内网多 IP 过渡入口保留 `PUBLIC_ORIGINS` 白名单兼容，生产不登记 | 已落实到 runbook 与 k3s43 验收拓扑 |
| Q5 | 组织和角色同步 | Zeus 负责身份认证，Manage 负责部门成员和角色。无自动提权 | 按需另行评审 |

## 10. 风险与外部依赖

| 风险 / 依赖 | 缓解 |
|---|---|
| zeus 对 `post_logout_redirect_uri` 仍按 `redirect_uris` 校验 | 过渡期把无 fragment 登出中转端点 `<origin>/api/v1/auth/oidc/logout/callback` 加入 `redirect_uris`；推动 zeus 侧独立 `post_logout_redirect_uris` 字段 |
| zeus `ValidRedirect` 拒绝带 `#` 的登出回跳地址 | 已新增无 fragment 中转端点 `/api/v1/auth/oidc/logout` + `/logout/callback`；`/#/manage/login` 仅作为本地 302 目标，不登记到 zeus |
| zeus back-channel logout token 形态（`typ=logout+jwt`、`aud`、`sid`、`jti`、无 `nonce`、`sub` 可缺）与 TuxBuddy 验签器兼容性 | manage 已按真实形态收紧校验并加单测（typ/aud/iat/exp/jti/nonce/events）；联调前用真实 token 样本复测；`sid` 精确吊销，`sub` 仅作降级 |
| `backchannel_logout_uris` 要求公网 HTTPS | zeus 配置校验接受公网 HTTPS URL；**投递时 zeus `netguard.Allow{}` 在拨号层拒绝解析到私网/回环的地址**（实测 `nip.io→10.60.226.44` 报 `backchannel logout POST failed`）。生产必须使用真实公网入口/DNS 或让 zeus 侧显式配置内网放行；k3s43 验收用 externalIP 公网 IP DNAT 临时验证，见 runbook §9 |
| 反向代理覆盖 `X-Forwarded-Proto` 导致 Secure Cookie / HTTPS scheme 判定错误 | 前端 nginx 必须透传外层 `X-Forwarded-Proto`（无该头才回退 `$scheme`）：manage 部署示例已改为 `map $http_x_forwarded_proto $upstream_proto` |
| 多入口 IP:port 与 zeus 精确白名单漂移 | 白名单清单与 zeus 登记同一份 runbook；启动日志打印生效 origin 列表（不含 secret） |
| 多副本密钥不一致（`AUTH_JWT_SECRET` / `auth.jwt_secret` 漂移）导致 state 解封失败 | cluster 模式启动校验强制共享密钥；密钥轮换后在途 state 作废重登；本地口令登录兜底 |
| hash 路由的 `#` 与回跳/登出冲突 | 登出已用无 fragment 中转；登录 `return_to` 只 302 到 `/#<path>`，前后端均有 `SanitizeReturnTo` 校验与单测 |
| storage 模式误开 OIDC | manage：`AUTH_COOKIE_ENABLED=false` 时 OIDC 自动禁用 + 告警，前端需 `VITE_AUTH_MODE=cookie` 构建 |
| email claim 未验证被用于账号接管 | 默认禁止 email 自动绑定；仅管理员显式绑定 |
| 存量 OIDC 绑定（仅 `oidc_sub`）迁移到 `(iss, sub)` | manage `RepairData` 按 `AUTH_OIDC_ISSUER_URL` 回填（release 需带配置执行 `make migrate` 或在修复阶段运行；未配置 issuer 告警跳过）；重复 `sub` 保留最早一行、其余解绑并告警，管理员可重新显式绑定 |
| state 重放错误码与文档旧口径不一致 | 重复回调由 IdP 授权码一次性拒绝 → `exchange_failed`（仍不能建立新会话）；验收口径已改为「重复回调不能建立新会话」，不引入服务端 state 消费存储 |
| 会话/登出账本 DB 故障 | `user_sessions` / `oidc_logout_jtis` 随 schema 迁移建表；会话 CREATE 失败返回错误、登录 fail-closed；`oidc_logout_jtis` 过期行清理 |
| 多副本 JWT 吊销依赖 Redis（内存为权威） | DB 会话吊销全副本即时；JWT 黑名单在未配 Redis 时仅本副本生效——生产多副本建议配置 Redis 或缩短 TTL（沿用 issue #32 口径） |


<details>
<summary>历史附注 · 扁鹊项目已删除，以下只记录 2026-12-18 的实现</summary>

原应用的界面、会话和测试记录仅供追溯。当前部署以 §1.1 和[上线手册](2026-12-18-zeus-oidc-rollout-runbook.md)为准。

- 登录弹框改为「企业账号登录（SSO）」主入口 + 分隔线「或使用本地账号」+ 本地「登录 / 注册」Tabs（未启用 OIDC 时原样）；点击 SSO 进 `#/sso/redirect?return_to=<当前 console URL>` 全屏发起过渡页（250ms 后跳 IdP，可取消并打开本地登录框）；回调统一落 `#/sso/callback?sso_code=…&return_to=…` 全屏回调页（`POST /api/v1/auth/oidc/exchange` 同源自动携带绑定 Cookie `bianque_oidc_exchange_<hash16>`，一次核销 → 校验当前会话后回 return_to；失败 `?sso_error=<白名单 code>` 展示中文文案与重试/本地登录）；旧 query `?sso_code=` / `?sso_error=` 入口由 `normalizeLegacySsoQuery` 归一为 hash 路由兼容；`logout()` 调 `POST /api/v1/auth/logout` 后再清 localStorage。
- 口令会话提供「退出登录」。OIDC 会话显示「统一退出」，经 Zeus 回调后可继续处理同浏览器的对端会话，见 `5.4。
- **bianque（一次性交换码替代 URL token，已落地）**：
  - 回调验签后通过 `LoginOidc` 签发令牌，生成 60 秒有效的一次性 `sso_code`，跳转到 `/console/#/sso/callback?sso_code=…&return_to=…`。
  - 每个交换码对应独立的 HttpOnly Cookie `bianque_oidc_exchange_<hash16>`，限定在 `/api/v1/auth/oidc/exchange`。服务端校验交换码和浏览器绑定值的哈希，在同一事务中核销并清空暂存的 JWT。滚动升级期间兼容旧版固定名 Cookie。
  - Cookie 模式发起 `POST /api/v1/auth/oidc/exchange?session=cookie`，响应只建立会话，令牌字段为空。storage 模式继续使用无查询参数的接口获取 JWT。回调页确认 `/auth/me` 返回本次登录的账号后才展示成功。
- ✅ `biz/handler/bianque/bianque_api.go`：`OidcLogin` 走 origin 白名单 + `return_to`；`OidcCallback` 改一次性 `sso_code`（浏览器绑定 Cookie `bianque_oidc_exchange_<hash16>`）+ 白名单错误码；新增 `/api/v1/auth/oidc/exchange`、`/api/v1/auth/oidc/backchannel-logout`（按 sid 精确吊销）、`POST /api/v1/auth/logout`。
- ✅ P2 cookie 会话：`internal/auth/cookie.go` + `auth.go`（Cookie/Bearer 双凭证、Bearer 优先、写方法 CSRF 双提交、tolerant 模式）；`internal/model/console_session.go` + `repo/repo_console_session.go` 表 `bq_console_session`（用户/角色/CSRF/source/issuer/sub/sid/jti/epoch/last_seen/expires_at）；`internal/service/identity/console_session.go` 会话创建/滑动续期/空闲与绝对过期/吊销；`biz/handler/bianque/bianque_api.go` 登录/注册/OIDC exchange 签发、改密轮换会话、本地登出按 jti 吊销并删行清 Cookie，统一登出按 sid 吊销；`internal/conf/config.go` `auth.cookie.*` 与 `BQ_AUTH_COOKIE_*` env；`web/src/api/client.ts` cookie 模式默认生产启用（令牌不落 localStorage，credentials include + CSRF header），SSE/分享页/overview 统一改造，新增 `client.cookie.test.ts`。
- ✅（P2）bianque 收敛到 HttpOnly cookie 会话（与 manage 同构）：`bq_console_session` 服务端会话表 + `bianque_session` HttpOnly/Secure/SameSite=Lax Cookie + `bianque_csrf` 双提交 + `X-CSRF-Token` 写方法校验；登录/注册/OIDC 一次性交换统一签发服务端会话，改密吊销旧会话并重签，本地登出按 jti 吊销并删行清 Cookie，统一登出按 sid 吊销；空闲 30m / 绝对 12h 可配。前端生产构建默认 cookie 模式（`VITE_AUTH_MODE=storage` 显式兜底，令牌不落 localStorage），SSE/分享页统一走 credentials+CSRF；`pnpm test`（129 files / 946 tests）与 `pnpm build` 通过。storage 模式保留原有 Bearer 兼容路径。

</details>
