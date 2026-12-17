# TuxBuddy 接入 zeus OIDC 重设计（登录页 / 配置 / 跳转链）

- 日期：2026-12-18
- 状态：Draft（Q1/Q2 已定案并落地；Q3–Q5 待拍板）
- 范围：TuxBuddy 侧各应用（manage-service + manage-frontend、bianque + bianque/web）以 zeus 为 OP 的 OIDC 登录接入
- 上游规范：zeus 仓 `docs/oidc-integration-standard.md`（协议事实源以其 discovery 与现网为准；本文只写 TuxBuddy 侧的契约与缺口）
- 实现追踪：manage-service issue #23（OIDC RP 首版）

## 0. 角色与范围
- **zeus = OP（IdP）**：discovery / JWKS / authorize / oidc/token / userinfo / introspect / revoke / endsession（+ back-channel logout）。
- **TuxBuddy 应用 = 机密 RP**（authorization code + PKCE S256），浏览器为 user-agent。
- **不在范围**：zeus 侧管理页/客户端登记面改造（属 zeus 仓自身设计）；TuxBuddy 自建 IdP；SAML/LDAP；ai-service / system-monitor / ai-agent / manage-agent（无浏览器登录面）。

## 1. 现状与问题

### 1.1 两条接入线

#### A. manage 控制面（manage-service + manage-frontend）
- 后端已实现（issue #23）：`manage-service/internal/app/auth/oidc.go`（discovery、PKCE、state/nonce、验签、JIT/绑定、back-channel）与 `internal/transport/http/parity/oidc.go`（`GET /api/v1/auth/oidc/status|login|callback`、`POST /api/v1/auth/oidc/backchannel-logout`）。
- 配置 `AUTH_OIDC_*`：见 `internal/conf/config.go:416-448,870-880`（enabled / issuer_url / client_id / client_secret 仅 env / redirect_url / scopes / email_claim / link_by_email / login_redirect；原 admin_claim(_value) 已按 Q2 移除）。
- **前端未接**：`manage-frontend/src/pages/manage/Login.vue` 只有本地账号密码表单；`src` 全仓无 OIDC 调用（无 status、无 SSO 按钮、无回调落地/错误展示）。
- 路由为 hash 模式（`src/router/index.js:273-274` `createWebHashHistory()`）。
- 回调 302 `target + "#oidc_token=" + token`（`parity/oidc.go:75`）无条件拼 fragment：cookie 模式下 token 仍进 URL；hash 路由把 `#oidc_token=...` 当路由路径解析；storage 模式也无前端消费方。`IssueSessionCookies` 仅在 `AUTH_COOKIE_ENABLED` 开启时种 cookie（`middleware/session.go:34`）。
- state/nonce/verifier 存进程内 map（`oidc.go:46-78` `oidcStateStore`）：多副本或滚动发版时回调落到另一副本 → `invalid or expired state`。
- state 未绑定 `redirect_uri` / 回跳目标：登录后固定 302 到 `AUTH_OIDC_LOGIN_REDIRECT`（缺省 `/`），深链丢失；`redirect_uri` 是静态单值（`AUTH_OIDC_REDIRECT_URL`），多入口（多 IP:port）下非本入口回调无法通过 zeus 精确匹配。
- 回调失败 `resp.Fail` 返回 JSON，浏览器直接看到一屏 JSON。

#### B. bianque（bianque + bianque/web，存量，迁移/退役评估中）
- `bianque/internal/auth/oidc.go`：自带 discovery/JWKS/PKCE 客户端（`OidcClient`），`BeginLogin(ctx, redirectURI, clientID)`（:226）、`CompleteLogin(...)`（:258）；handler 在 `biz/handler/bianque/bianque_api.go:3683-3770`，路由 `biz/router/bianque/bianque.go:258-261`。
- `redirect_uri` 由请求 `X-Forwarded-Proto` + Host 现场推导（`oidcRedirectURI`，:3762-3770），无白名单校验；state 同存进程内 `flows` map。
- 登录弹框有 SSO 按钮（`web/src/components/auth/LoginDialog.tsx`）；`authStore.bootstrap()` 消费 `?token=` / `?sso_error=`（`web/src/store/authStore.ts:52-66`）。
- 回调 302 `<console>?token=<JWT>` 或 `?sso_error=<err.Error()>`（`bianque_api.go:3734`）：token 走 URL query；错误原文进 URL；无 back-channel 端点；`logout()` 只清 localStorage。
- 配置 `auth.oidc.*`（`internal/conf/config.go:714-736`）+ `BQ_AUTH_OIDC_{ISSUER,CLIENT_ID,CLIENT_SECRET}` env 覆盖；`username_claim` 缺省 `preferred_username`（回落 email→sub）、`auto_link` 同名自动绑定（已按 Q2 改为缺省 false）、`console_redirect`、`team_sync` 读 `groups` claim。

#### C. zeus 侧前提（来自 zeus 对接标准）
- code + PKCE S256、`client_secret_basic` / `client_secret_post`、RS256 id_token、discovery、endsession、back-channel logout。
- claim：`sub`（用户 ID 十进制字符串）；`profile` → `preferred_username`、`nickname`；`email` → `email`。**没有 `groups`、角色、部门 claim**（`phone_number` 只在 userinfo）。
- `post_logout_redirect_uri` 目前按客户端 `redirect_uris` 校验（zeus `auth-edge/sso/internal/logic/endsession.go:33`）；`backchannel_logout_uris` 要求公网 HTTPS。
- `redirect_uri` 逐字精确匹配（含协议 / 主机 / 端口 / 路径 / 查询串）。

### 1.2 问题清单

| # | 问题 | 证据 | 影响 |
|---|---|---|---|
| P1 | manage 前端没有 SSO 入口与回调落地 | `manage-frontend/src/pages/manage/Login.vue`、`src` 无 OIDC 引用 | manage 控制台无法使用 OIDC 登录 |
| P2 | 回调把 JWT 拼进 `#oidc_token=` | `parity/oidc.go:75` | token 进 URL / 浏览器历史；与 hash 路由冲突；cookie 模式多余暴露 |
| P3 | OIDC 不强制 cookie 模式，storage 模式无消费方 | `middleware/session.go:34`、`oidc.go` | 同一登录入口存在两种会话语义，行为不可预期 |
| P4 | state 存进程内 map | manage `oidc.go:46-78`；bianque `oidc.go:97` | 多副本 / 滚动发版回调错副本即失败；集群部署不可用 |
| P5 | `redirect_uri` 管理缺失：manage 静态单值、bianque 由 Host 推导 | `AUTH_OIDC_REDIRECT_URL`；`bianque_api.go:3762-3770` | 多入口下 400；Host 可注入；与 zeus 精确白名单容易漂移 |
| P6 | 错误处理差：manage JSON 报错、bianque 原文 `err.Error()` 进 URL | `parity/oidc.go`、`bianque_api.go:3734` | 用户看到 JSON / 泄漏内部信息；无统一错误码与文案 |
| P7 | 深链与回跳丢失；return_to 无校验 | `AUTH_OIDC_LOGIN_REDIRECT` 缺省 `/`；bianque 无 return_to | 登录后落首页，进不了原页面 |
| P8 | 账号映射过宽：email 自动绑定 + admin/groups claim | manage `upsertOIDCUser`（email 匹配 + `AUTH_OIDC_ADMIN_CLAIM`）；bianque `auto_link` / `team_sync` | zeus 不声明 email 已验证、不发角色/groups claim ⇒ 接管超管 / 同步永远为空 |
| P9 | 登出链不完整：无 RP 发起登出；bianque 无 back-channel 与服务端吊销 | `authStore.ts` `logout()`；bianque 无 backchannel 路由 | zeus 登出后 bianque 会话仍有效；用户退出未联动统一身份 |
| P10 | 回调经 `?token=` 传递 token（bianque） | `bianque_api.go:3734` | JWT 落 URL 查询串（历史、日志、Referer） |

## 2. 目标与设计原则
### 2.1 目标
1. 两个控制台都能在登录页一键走 zeus 统一身份登录，本地账号作为回落，未启用 OIDC 时登录面零变化。
2. 配置单一口径、逐项白名单（issuer / 回调 / 回跳 / 入口 origin），Secret 只在部署 secret 中出现。
3. 跳转链服务端持有 state，回调落地不再把 token 放 URL，支持多副本与深链回跳。
4. 错误可读、可定位：统一错误码 + 前端文案；原始细节只进服务端日志。
5. 身份映射收紧到 `sub`：不按未验证 email 自动绑定、不凭 claim 自动升超管。
6. 登出链闭环：本地登出、RP 发起登出、zeus back-channel 吊销三件套。

### 2.2 设计原则
- **服务端持有授权上下文**：state 与 redirect_uri 绑定、一次消费；回调不信任 query 里的任何绑定值。
- **凭据不上 URL**：JWT / secret 不进查询串或 fragment。
- **显式失败**：OIDC 配置不完整、存储不可用、会话模式不匹配 → 关闭入口并明确日志，不半开。
- **渐进兼容**：本地账号登录、storage 模式（非 OIDC 路径）保持现状。

## 3. 配置设计

### 3.1 统一配置口径

| 含义 | manage-service（env） | bianque（env / yaml） | 统一口径 |
|---|---|---|---|
| 总开关 | `AUTH_OIDC_ENABLED` | 三要素齐即启用（建议新增 `BQ_AUTH_OIDC_ENABLED` 显式开关，缺省三要素判定） | 显式开关优先；未启用 = 入口不渲染 |
| issuer | `AUTH_OIDC_ISSUER_URL` | `BQ_AUTH_OIDC_ISSUER` / `auth.oidc.issuer` | zeus 对外地址（与 discovery 中 issuer 逐字一致） |
| client_id | `AUTH_OIDC_CLIENT_ID` | `BQ_AUTH_OIDC_CLIENT_ID` / `auth.oidc.client_id` | 每应用每环境独立（见 §3.3） |
| client_secret | `AUTH_OIDC_CLIENT_SECRET`（仅 env） | `BQ_AUTH_OIDC_CLIENT_SECRET`（仅 env） | 不进 git / yaml；见 §3.3 |
| redirect_uri | `AUTH_OIDC_REDIRECT_URL`（静态单值，保留） | 无（Host 推导，需改） | 新增 `PUBLIC_ORIGINS` 白名单；显式 `REDIRECT_URL` 最高优先（§3.2） |
| 允许入口 origin | **新增** `AUTH_OIDC_PUBLIC_ORIGINS` | **新增** `BQ_AUTH_OIDC_PUBLIC_ORIGINS` | 逗号分隔 origin；与 zeus 回调白名单一一对应 |
| scopes | `AUTH_OIDC_SCOPES`（缺省 `openid,profile,email`） | `auth.oidc.scopes`（缺省同） | 固定 `openid profile email`；不请求 phone |
| 账号/显示名 claim | `AUTH_OIDC_EMAIL_CLAIM` | `auth.oidc.username_claim` | email 用 `email`；显示名 `preferred_username` → `nickname` → email local-part → `oidc-<sub>` |
| email 自动绑定 | **新增** `AUTH_OIDC_LINK_BY_EMAIL`（缺省 false） | `auth.oidc.auto_link`（改为缺省 false） | 仅显式开启允许；超管 / 已绑他 sub / 禁用账号一律拒绝 |
| 默认落地 | `AUTH_OIDC_LOGIN_REDIRECT`（保留作缺省） | `auth.oidc.console_redirect`（缺省 `/console/`） | 有合法 return_to 用 return_to，否则用缺省 |
| 回跳白名单（return_to） | 站内相对路径（以 `/` 开头、非 `//`） | 同 | 服务端校验，非法丢弃回落缺省 |
| 登出后回跳 | **新增** `AUTH_OIDC_POST_LOGOUT_REDIRECT` | **新增** `auth.oidc.post_logout_redirect` | 缺省 = 登录页 URI；须在 zeus 登记 |
| back-channel 端点 | `/api/v1/auth/oidc/backchannel-logout`（已有） | **新增** 同路径 | 公网 HTTPS 可达（zeus 要求） |
| 会话模式 | **新增约束**：OIDC 启用必须 `AUTH_COOKIE_ENABLED=true` | localStorage/Bearer（现状） | manage：非 cookie 则 OIDC 禁用并报配置错误；bianque：见 §5.3 |
| 管理员/角色 | `AUTH_OIDC_ADMIN_CLAIM(_VALUE)` **已移除** | `team_sync`（对 zeus 不可用） | zeus 无角色/groups claim；不按 claim 提权，角色在 TuxBuddy 控制台管理 |

### 3.2 redirect_uri 与多入口
TuxBuddy 同一份产物常经多个入口访问（节点 IP:port 或统一域名），而 zeus 的 `redirect_uri` 是**逐字精确匹配**的白名单。规则：

1. 若配置了 `AUTH_OIDC_REDIRECT_URL`（或 `BQ_AUTH_OIDC_REDIRECT_URL`，BIANQUE 新增），它是唯一的回调地址（单入口 / 统一域名形态推荐使用）。
2. 否则使用 `*_OIDC_PUBLIC_ORIGINS`：`/login` 时取请求 origin（`X-Forwarded-Proto` 优先，回退请求 scheme；Host 取请求 Host），命中白名单才作为 `redirect_uri`；未命中 → 不发起跳转，返回 `400` 并记录 `redirect_origin_not_allowed` 日志。
3. 选定的 `redirect_uri` 写入 state 上下文；回调换票**只用 state 里保存的值**（不重算，避免代理/主机差异失配）。
4. 白名单必须与 zeus 客户端 `redirect_uris` 一一对应（`<origin>/api/v1/auth/oidc/callback`）。推荐生产收敛到单一 HTTPS origin，此时白名单只剩 1 条。
5. 修复 bianque `oidcRedirectURI` 的 Host 直取（Host 头注入面）；同样走白名单。

### 3.3 zeus 客户端登记清单（每环境每应用一份）

| 项 | manage | bianque |
|---|---|---|
| `client_id` | `tuxbuddy-manage` | `tuxbuddy-bianque` |
| 名称 | TuxBuddy 控制台 | Bianque 诊断台 |
| `redirect_uris` | `<origin>/api/v1/auth/oidc/callback`（白名单每个 origin 一条） | 同左 |
| `post_logout_redirect_uri` | `<origin>/#/manage/login` | `<origin>/console/` |
| `backchannel_logout_uri` | `<origin>/api/v1/auth/oidc/backchannel-logout`（HTTPS） | 同左 |
| scopes | `openid profile email` | `openid profile email` |
| PKCE | 必须 S256 | 必须 S256 |
| client_secret | 32–256 字节随机（`openssl rand -hex 32`），仅存部署 secret | 同左 |

- **每应用独立客户端**：吊销 / 审计 / 轮换互不影响；不给一个 client 混挂多个应用的回调。
- **post_logout 现状**：zeus 当前把 `post_logout_redirect_uri` 按 `redirect_uris` 校验，过渡期把登出落地 URI 也加入 `redirect_uris`；zeus 侧如新增独立 `post_logout_redirect_uris` 字段则迁移（见 §10 依赖）。
- **secret 轮换**：zeus 侧生成新 secret → 更新 TuxBuddy 部署 env/Secret → 滚动重启 → 旧 secret 失效；客户端 secret 失败锁定 5 次/15 分钟，轮换窗口内避免用错值探测。
- **issuer 与 discovery 可达**：TuxBuddy 服务端（非浏览器）必须能访问 `<issuer>/.well-known/openid-configuration`、JWKS、token 端点；反向代理形态下 issuer 必须与用户访问的 origin 同源一致。

### 3.4 需要废弃 / 调整的配置
- manage：`AUTH_OIDC_ADMIN_CLAIM` / `AUTH_OIDC_ADMIN_CLAIM_VALUE` 已移除（不再解析，不按 claim 提权）；新增 `AUTH_OIDC_LINK_BY_EMAIL`（缺省 false）；`AUTH_OIDC_ENABLED=true` 且 `AUTH_COOKIE_ENABLED=false` → 配置校验失败（OIDC 视为未启用 + 明确错误日志）。
- bianque：`team_sync` 对 zeus 不可用（无 `groups` claim）→ 保持缺省关闭并注明；`auto_link` 缺省已改为 false（§5.6）。

## 4. 登录页面设计

### 4.1 manage 控制台登录页（`/#/manage/login`）
- **布局**：现有本地账号表单保留；表单上方或分隔线下新增「**统一身份登录（SSO）**」按钮（主按钮样式；仅 `status.enabled=true` 时渲染），并注明「未开通统一身份时可继续使用本地账号」。
- **status 探测**：onMounted 调 `GET /api/v1/auth/oidc/status`；返回前不渲染或禁用 SSO 按钮（防闪现）；请求失败静默视为 disabled（本地登录零影响）。
- **点击**：`window.location.assign('/api/v1/auth/oidc/login' + (redirect ? '?redirect=' + encodeURIComponent(redirect) : ''))`；`redirect` 为站内路由路径（如 `/manage/dashboard?project_id=1`），不含域名。
- **错误态**：URL 带 `?sso_error=<code>` → 页面顶部错误横幅（文案见 §4.3）+ 「重新使用统一身份登录」/「使用本地账号登录」；读后 `history.replaceState` 清掉查询串。
- **成功态**：回调只负责种 cookie + 302 到 `/#<return_to 或 /manage/dashboard>`；前端 `restoreSession()`（`/api/v1/auth/me`）恢复用户；与本地登录一致执行 `resetProjectScope()` 与成功提示。
- **深链保留**：`redirectToLogin()` 跳登录页时把当前 `#/manage/...` 路径作为 `redirect` 带上；登录成功回原页。
- 已登录 zeus 会话时 authorize 直接发码，用户无感返回（符合预期）。

### 4.2 bianque 登录弹框
- 保留现有「企业账号登录（SSO）」按钮与匿名 / 注册入口；SSO 按钮同样由 `/api/v1/auth/oidc/status` 判据驱动（现状保留）。
- 失败以 `?sso_error=<code>` 映射为中文文案（不再把原始 `err.Error()` 放 URL）；登录弹框打开并提示，本地口令可兜底重试。
- 回调落地走 `console_redirect`（缺省 `/console/`）；落地页显示「正在完成登录…」过渡态 → 交换 code → `bootstrap()` 恢复身份。
- 登出入口提供「退出登录」与可选的「退出统一身份」（§5.4）。

### 4.3 统一错误码（URL 只带 code）

| code | 触发 | 建议文案 |
|---|---|---|
| `sso_disabled` | OIDC 未启用 / 配置不完整 | 统一身份登录未启用，请使用本地账号 |
| `state_invalid` | state 缺失 / 过期 / 重放 | 登录请求已过期或无效，请重新登录 |
| `idp_error` | IdP 回调带 `error`（如 `access_denied`） | 统一身份认证未完成（拒绝 / 取消），请重试 |
| `exchange_failed` | code 换票失败（code 失效 / PKCE / 客户端凭据错） | 统一身份校验失败，请重新登录；持续失败请联系管理员 |
| `id_token_invalid` | 验签 / iss / aud / exp / nonce 失败 | 统一身份返回的凭据无效 |
| `provider_unavailable` | discovery / JWKS / token 端点不可达 | 统一身份服务暂时不可用，请稍后再试 |
| `account_disabled` | 本地账号被禁用 | 账号已停用，请联系管理员 |
| `account_link_denied` | 首次登录不允许自动绑定 | 该统一身份尚未绑定本地账号，请联系管理员 |
| `internal_error` | 其他（如会话签发 / 存储故障） | 登录失败，请稍后再试 |

- 原始错误详情（含 IdP 返回）只写服务端日志（warn/error + `request_id`、`client_id`、`sub` 如有），不返回浏览器、不进 URL。

## 5. 跳转链设计

### 5.1 目标时序

```
浏览器(控制台)            manage-service(或 bianque)             zeus(OP)
  │ 打开深链 /#/manage/xxx      │                                     │
  │ 未登录 → 登录页 ?redirect=…  │                                     │
  │ 点击「统一身份登录(SSO)」     │                                     │
  │ GET /auth/oidc/login?redirect=… ───▶│ 校验 origin 白名单          │
  │                                     │ 生成 state/nonce/verifier   │
  │                                     │ 存 state 上下文(共享存储)    │
  │◀── 302 zeus /api/v1/sso/authorize?client_id=…&redirect_uri=…&scope=openid%20profile%20email&state=…&nonce=…&code_challenge=…&code_challenge_method=S256
  │ GET zeus authorize ───────────────────────────────────────────────▶│
  │   （无 zeus 会话 → zeus 登录页 → 登录 → 回 authorize 发码；有会话直接发码）
  │◀── 302 <redirect_uri>?code=…&state=… ──────────────────────────────┤
  │ GET /api/v1/auth/oidc/callback?code=…&state=… ───▶│ 消费 state（一次） │
  │                                     │ POST /api/v1/sso/oidc/token ───────▶│
  │                                     │   (client 凭据 + code + code_verifier)
  │                                     │◀── id_token + access_token ────────┤
  │                                     │ 验签/iss/aud/exp/nonce → 映射用户    │
  │                                     │ 建会话（manage: cookie；bianque: sso_code）
  │◀── 302 /#/manage/dashboard（manage：无 token 在 URL）             │
  │ GET /api/v1/auth/me（cookie）/ 交换 sso_code → 身份恢复            │
```

### 5.2 授权上下文（state）与多副本
- 上下文内容：`state`、`nonce`、`verifier`（PKCE）、`redirect_uri`（登录时选定）、`return_to`（站内路径）、`client_id`（bianque 匿名会话收编锚点）、`created_at`。
- 存储（**不得再用进程内 map；Q1 已定案：B 加密 Cookie**）：
  - **采用 B（AES-256-GCM 加密 Cookie）**：HttpOnly + SameSite=Lax + Secure(按请求 scheme) + `Path=/api/v1/auth/oidc`，TTL 10 分钟；Cookie 名 manage `manage_oidc_state`、bianque `bianque_oidc_state`；内容为 `state/nonce/verifier/redirect_uri/client_id/created_at` 的密文（AAD 做域分隔）。回调时解封、TTL 校验、与 query 的 `state` 恒定时间比对，并无条件清除 Cookie。
  - **不选 A（Redis）的原因**：manage 的 Redis 是可选项（默认关闭、fail-open 写穿），bianque 的 Redis 仅 cluster 的 timertask 使用、未接入鉴权 handler；两仓均已有可跨副本共享的密钥（manage `AUTH_JWT_SECRET`、bianque `auth.jwt_secret`，cluster 下强制显式共享，manage 开发缺省密钥时 OIDC 停用）。加密 Cookie 无新增部署依赖，多副本只需密钥一致。
  - 密钥派生：`SHA-256(域分隔串 || 共享密钥)` → AES-256-GCM；密钥轮换后在途 state 立即失效（重登即可）。
- 一次性语义：回调即清除 state Cookie（浏览器侧单次）+ IdP 授权码一次性（重放同一 `code` 换票失败）；无服务端 state 记录。过期 / 篡改 / 缺失 / state 不一致 / 重放 → `state_invalid`。
- 回调只用 state 中的 `redirect_uri` 与 `return_to`，忽略 query 中任何额外绑定参数；拒绝重复参数（`state`、`code` 出现多次 → 错误码）。

### 5.3 回调落地与凭据传递
- **manage（唯一支持形态：cookie 会话）**：
  - 回调：消费 state → 换票验签 → 映射用户 → `IssueSessionCookies` → 302 `/#<return_to 或 /manage/dashboard>`。
  - **删除** `#oidc_token=` 拼接（`parity/oidc.go:75`）；OIDC 不再有 storage 模式路径。**消除 hash 路由冲突**。
  - 约束：`AUTH_OIDC_ENABLED=true` 且 `AUTH_COOKIE_ENABLED=false` → OIDC 不启用并输出配置错误；本地口令登录不受影响。
- **bianque（一次性交换码替代 URL token）**：
  - 回调：消费 state → 换票验签 → `LoginOidc` → 生成一次性 `sso_code`（随机 256-bit，服务端存储 TTL 30–60 秒、一次消费，Redis / 共享存储） → 302 `<console>?sso_code=<code>`。
  - 前端：`bootstrap()` 读 `sso_code` → `POST /api/v1/auth/oidc/exchange {code}` → 拿到 `{token, role, username}` → 落 localStorage → `replaceState` 清掉 query；交换失败按错误码展示。
  - 长期目标：与 manage 对齐为 HttpOnly cookie 会话（BFF），届时退役 localStorage token。
- 回调错误：统一 302 到登录页/落地页 + `sso_error=<code>`（§4.3）；仅在 `console_redirect` 本身非法时返回纯文本 500。

### 5.4 登出链
- **本地登出（保持/补齐）**：manage `POST /api/v1/auth/logout`（吊销服务端会话 + 清 cookie，已有）；bianque 增加服务端登出（吊销该 token / 会话记录），不再只清 localStorage。
- **「退出统一身份」**：浏览器顶层跳 zeus
  `GET /api/v1/sso/endsession?client_id=<client_id>&post_logout_redirect_uri=<登录页 URI>&state=<随机>`
  （有 `id_token_hint` 时优先携带）；zeus 校验后销毁 SSO 会话、向参与 RP 异步 back-channel 通知、302 回 `post_logout_redirect_uri`（带 state）。TuxBuddy 本地会话应先清或随回跳再清。
- **Back-channel（zeus 主动推）**：
  - manage：已有 `POST /api/v1/auth/oidc/backchannel-logout`（`parity/oidc.go:82`，验签 + `events` + 按 `sub` 吊销 JWT/会话）。补充校验：`typ=logout+jwt`、`aud` 必须含本 `client_id`（现状 `SkipClientIDCheck: true` 过宽）、`iat/exp`、`jti` 去重（重放拒绝/幂等）、可选 `sid` 核对。
  - bianque：**新增**同路径端点 + 按 `sub` 吊销该用户所有 OIDC 签发 token（jti 黑名单 / token 版本号）并清理会话缓存。
  - 部署依赖：zeus 的 `backchannel_logout_uris` 要求公网 HTTPS ⇒ TuxBuddy 入口必须 HTTPS 可达（见 §10）。
- 前端 401 兜底不变：会话被 back-channel 吊销后下一次请求 401 → 跳登录页。

### 5.5 跳转终止态矩阵

| 场景 | 行为 |
|---|---|
| `status.enabled=false` / 探测失败 | 登录页不渲染 SSO 按钮（本地登录零变化） |
| IdP 回调带 `error=`（如 `access_denied`、`login_required`） | 302 登录页 `?sso_error=idp_error`（不换票） |
| `state` 缺失 / 过期 / 重放 / Cookie 不匹配 | 302 登录页 `?sso_error=state_invalid` |
| `code` 缺失 / 重复参数 | 302 登录页 `?sso_error=exchange_failed` |
| code 换票失败 / PKCE 不匹配 / 客户端凭据错 | 记录日志（不含 secret/code），302 `?sso_error=exchange_failed` |
| id_token 验签 / iss / aud / exp / nonce 失败 | 302 `?sso_error=id_token_invalid` |
| discovery / JWKS / token 端点超时不可达 | 302 `?sso_error=provider_unavailable` |
| 用户 `status != active` | 302 `?sso_error=account_disabled` |
| 首次登录且不允许自动绑定 | 302 `?sso_error=account_link_denied` |
| `return_to` 非法（非 `/` 开头 / `//` / 含控制字符） | 丢弃非法值，回落缺省落地页 |
| 请求 origin 不在 `PUBLIC_ORIGINS` | 400（不发起跳转），记录 `redirect_origin_not_allowed` |
| OIDC 启用但 cookie 模式关闭（manage） | OIDC 不启用 + 配置错误日志 |
| state Cookie 缺失 / 篡改 / 过期 / 密钥不一致（副本间密钥漂移） | 302 `?sso_error=state_invalid`（fail-closed，不降级） |
| back-channel logout_token 非法 / 重放 | 400 / 拒绝（幂等，无副作用） |

### 5.6 身份映射契约
- **主键 `sub`**：本地存 `oidc_sub`（manage `model.User.OIDCSub`）；bianque 的 `LoginOidc(sub, …)` 绑定不变。id_token 验签 + iss/aud/exp/nonce 校验保留。
- **首次登录（Q2 已定案）**：默认 **JIT 建普通用户**（manage：随机 bcrypt 口令不可本地登录；bianque：role=user、无口令）。**不按 email 自动绑定已有本地账号**（zeus 不声明 email 已验证，manage 原先 email 匹配即绑定并可被 claim 升超管 ⇒ 接管面；现已收口）：
  - manage：`upsertOIDCUser` 第 2 步改为配置门控 `AUTH_OIDC_LINK_BY_EMAIL`（**缺省 false**）；开启时也只允许绑定普通 active 账号——超管、已绑其他 sub、禁用账号一律拒绝；`AUTH_OIDC_ADMIN_CLAIM(_VALUE)` 不再解析（不按 claim 提权）。
  - bianque：`auth.oidc.auto_link` 缺省已改为 false（冲突即拒，不绑定同名账号）；同名绑定仅在显式开启时生效，已绑他 sub 恒拒。
  - 需要绑定的存量账号由管理员在控制台显式绑定 `sub`（或显式开启 link_by_email / auto_link）。
  - 禁用账号（`status != active` / `DisabledAt != nil`）在 manage 与 bianque 均拒绝，JIT 不重建、不重新激活。
- **角色**：zeus 不发角色 / groups claim ⇒ 不做 SSO 自动超管 / 自动入队；manage 首个超管走本地初始化账号，后续角色在控制台分配；bianque `team_sync` 对 zeus 留空（关闭）。
- **显示名 / 用户名**：`preferred_username` 优先 → `nickname` → email local-part → `oidc-<sub 前 12 位>`；冲突退避沿用现有 `uniqueOIDCUsername`。
- **禁用账号**：`status != active` → 拒绝（`account_disabled`），JIT 不重建、不重新激活。

## 6. 接口与改动清单

### 6.1 manage-service

| 端点 / 文件 | 变更 |
|---|---|
| `GET /api/v1/auth/oidc/status` | 保持；`enabled` 计入「cookie 模式已开」条件（未开则 false） |
| `GET /api/v1/auth/oidc/login` | 接收 `redirect`（站内路径，校验后存 state）；按 §3.2 选 `redirect_uri`；state 存共享存储 |
| `GET /api/v1/auth/oidc/callback` | 消费 state → 换票验签 → 映射用户 → cookie 会话 → 302 `/#<return_to>`；删除 `#oidc_token`；错误 302 `/#/manage/login?sso_error=<code>` |
| `POST /api/v1/auth/oidc/backchannel-logout` | 收紧 `typ/aud/jti` 校验 |
| `internal/conf/config.go` | 新增 `AUTH_OIDC_PUBLIC_ORIGINS`、`AUTH_OIDC_LINK_BY_EMAIL`、`AUTH_OIDC_POST_LOGOUT_REDIRECT`；OIDC 启用且 cookie 关 → 配置校验失败 |
| `internal/app/auth/oidc.go` | state 改为 AES-256-GCM 加密 Cookie（Q1）；error code 映射；账号映射收紧（link_by_email 缺省关、去除 admin claim 提权、禁用账号拒绝；Q2） |
| `internal/transport/http/parity/oidc.go` | 回调重写（cookie 302 / 错误码）；去掉 fragment |
| `internal/transport/http/middleware/session.go` | 会话签发失败时 OIDC 回调不得重定向成功（fail-closed） |

### 6.2 manage-frontend
- `src/pages/manage/Login.vue`：SSO 按钮（`oidcStatus()` 判据）+ 错误横幅 + `redirect` 透传 + 清理 URL。
- `src/manage/api/account.ts`：新增 `oidcStatus()`、`oidcLogoutUrl()`（可选「退出统一身份」）。
- `src/manage/auth.ts`：`redirectToLogin()` 携带当前深链；`restoreSession()` 语义不变。
- 测试：Login.vue / auth 单测补 SSO 按钮显隐、错误码文案、`redirect` 保留、回调后 401/恢复。

### 6.3 bianque
- `biz/handler/bianque/bianque_api.go`：`OidcLogin` 走 origin 白名单 + return_to；`OidcCallback` 改一次性 `sso_code` + 错误码；新增 `/api/v1/auth/oidc/exchange`、`/api/v1/auth/oidc/backchannel-logout`、服务端登出。
- `internal/auth/oidc.go`：state 改为 AES-256-GCM 加密 Cookie（Q1，已落地）；回调换票用 state 里的 `redirect_uri`（已落地）；错误类型细分。
- `internal/conf/config.go` / `config_env.go`：新增 `public_origins`、`post_logout_redirect`、`auto_link` 默认 false。
- `web/src/store/authStore.ts`、`LoginDialog.tsx`、`api/auth.ts`：`sso_code` 交换；错误码文案；退出统一身份。

### 6.4 部署与文档
- `manage` 部署示例（k8s / compose）补 `AUTH_OIDC_*` 与 secret 挂载说明；`manage-frontend` 无需新增构建变量。
- zeus 客户端登记清单（§3.3）落成 runbook（对接 zeus 运维 / 配置单）。
- 更新本文所述两个服务的 README / 配置注释。

## 7. 分期实施

### P0（正确性与安全底线，可上线）
1. state 存储外置（已定案：AES-256-GCM 加密 Cookie；manage/bianque 均已移除进程内 map）。
2. `redirect_uri` 来自 origin 白名单 + 存入 state；回调不再重算；修复 Host 直取。
3. manage 回调去 `#oidc_token`、**OIDC 强制 cookie 模式**（配置校验）；错误码 302；`return_to` 深链。
4. manage 登录页 SSO 入口（status 驱动）+ 错误横幅 + 深链保留。
5. 身份映射收紧：email 自动绑定缺省关；不做 admin claim 升超管。
6. 测试：manage-service 单测扩展（state 重放/多实例语义、错误码、return_to、cookie 关）、manage-frontend 单测；`go test ./internal/app/auth/... ./internal/transport/http/parity/...` 绿。

### P1（登出闭环与 bianque 对齐）
1. manage back-channel 校验收紧（`typ/aud/jti`）；「退出统一身份」（endsession）。
2. bianque：一次性 `sso_code` 交换、错误码、origin 白名单、back-channel 端点 + 服务端吊销、服务端登出；若维持 localStorage 模式则至少完成「token 出 URL」。
3. zeus 登记清单与部署示例落地；联调脚本/验收。

### P2（收敛）
- bianque 收敛到 HttpOnly cookie 会话（与 manage 一致）；storage 模式仅保留本地账号路径（或随迁移退役）。
- 如 zeus 侧提供 groups / 角色 claim，再做组织/团队同步（当前明确不做）。

## 8. 验收清单
1. **零影响**：OIDC 未启用时，两控制台登录页与本地登录行为逐像素/逐接口不变（`status.enabled=false`）。
2. **manage 入口**：启用后 `/#/manage/login` 出现「统一身份登录（SSO）」；点击 302 到 zeus authorize（带 PKCE `code_challenge_method=S256`、`scope=openid profile email`、`state`、`nonce`）。
3. **多副本**：副本 A 发起 login，回调打到副本 B 成功；state 重放被拒（`state_invalid`）。
4. **回调落地**：成功后 302 到 `/#<return_to>`，URL 不含 token；`/auth/me` 恢复用户；深链回到原页面。
5. **错误路径**：zeus 拒绝（`access_denied`）、state 过期、Provider 不可达、账号禁用、origin 不在白名单 → 对应错误码/400，前端出现可读文案，日志有细节。
6. **cookie 约束**：`AUTH_OIDC_ENABLED=true` + `AUTH_COOKIE_ENABLED=false` → `status.enabled=false` + 配置错误日志；本地登录正常。
7. **身份**：首次登录建普通用户；不因 email 相同自动接管已有（尤其超管）账号；不因任何 claim 自动升超管；禁用用户被拒且不被 JIT 重建。
8. **登出**：本地登出清会话；「退出统一身份」经 zeus endsession 回跳；zeus back-channel 后 manage / bianque 会话或 token 立即失效（下一请求 401）。
9. **bianque**：回调 URL 不再出现 `token=`；`sso_code` 一次有效；`sso_error` 只含白名单 code。
10. **回归**：`go test ./internal/app/auth/... ./internal/transport/http/parity/...`、manage-frontend vitest、bianque 相关测试全绿；组织仓 `python3 scripts/check-docs.py` 通过。

## 9. 待拍板事项

| # | 事项 | 建议 | 影响 |
|---|---|---|---|
| Q1 | state 存储选型：Redis（A）还是签名 Cookie（B） | **已定案：B 加密 Cookie（AES-256-GCM）**。manage/bianque 均以共享密钥派生 AES-GCM 密钥，HttpOnly+SameSite=Lax+Secure(按 scheme)，Path=/api/v1/auth/oidc，TTL 10 分钟；不选 Redis（manage Redis 可选、bianque Redis 未接入鉴权链路，避免新增部署依赖）；一次消费 = 回调清 Cookie + IdP 授权码一次性 | 已实现于两仓 |
| Q2 | 首次登录账号策略：默认 JIT 新用户（推荐）还是允许 email 自动绑定 | **已定案：默认 JIT 建普通用户 + 禁止 email 自动绑定 + 不按 admin claim 提权 + 禁用账号拒绝**。manage `AUTH_OIDC_LINK_BY_EMAIL` 缺省 false（显式开也仅限普通 active 账号，超管/已绑他 sub/禁用拒绝）；bianque `auto_link` 缺省 false；需要绑定走管理员显式绑定 | 已实现于两仓 |
| Q3 | bianque 是否纳入本轮（迁移/退役评估中） | 若仍在线运营：做 P1 全量对齐；若计划退役：仅做 P0 最小安全修复（token 出 URL + Host 白名单） | 范围与工作量 |
| Q4 | 统一入口：是否收敛为单一 HTTPS 域名 / 入口 | 建议收敛（redirect_uris 1 条、back-channel HTTPS 可达、issuer 一致） | zeus 登记条数与运维 |
| Q5 | 是否需要 zeus 提供 groups / 角色 claim 以做组织同步 | 暂不需要（本地角色管理） | 依赖 zeus 扩展 |

## 10. 风险与外部依赖

| 风险 / 依赖 | 缓解 |
|---|---|
| zeus 对 `post_logout_redirect_uri` 仍按 `redirect_uris` 校验 | 过渡期把登出落地 URI 加入 `redirect_uris`；推动 zeus 侧独立 `post_logout_redirect_uris` 字段 |
| zeus back-channel logout token 形态（`typ=logout+jwt`、`aud`、`sid`、`jti`）与 TuxBuddy 验签器兼容性 | 联调前用真实 token 样本做单测；manage 收紧 `aud` 校验时按 zeus 规范对齐 |
| `backchannel_logout_uris` 要求公网 HTTPS | 入口统一 HTTPS；纯内网明文环境需先解决 TLS 入口（不得降级跳过校验） |
| 多入口 IP:port 与 zeus 精确白名单漂移 | 白名单清单与 zeus 登记同一份 runbook；启动日志打印生效 origin 列表（不含 secret） |
| 多副本密钥不一致（`AUTH_JWT_SECRET` / `auth.jwt_secret` 漂移）导致 state 解封失败 | cluster 模式启动校验强制共享密钥；密钥轮换后在途 state 作废重登；本地口令登录兜底 |
| hash 路由的 return_to 约定与 `#` 冲突 | 回调只 302 到 `/#<path>`；`return_to` 校验单测覆盖 |
| storage 模式误开 OIDC | 配置校验拒绝启用（manage）；bianque 走一次性交换码后长期收敛 cookie |
| email claim 未验证被用于账号接管 | 默认禁止 email 自动绑定；仅管理员显式绑定 |
| bianque 退役评估未定导致投入浪费 | 先拍板 Q3；最小安全修复优先 |
