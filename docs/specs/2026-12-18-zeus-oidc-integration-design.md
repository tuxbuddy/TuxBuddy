# TuxBuddy 接入 zeus OIDC 重设计（登录页 / 配置 / 跳转链）

- 日期：2026-12-18
- 状态：Draft（Q1–Q5 均已定案；P0/P1 全部落地：共享会话、身份主键 `(iss, sub)`、origin 白名单与 `return_to` 深链、错误码、登录页/前端、bianque `sso_code` 浏览器绑定 + back-channel + 服务端登出；P2 bianque HttpOnly cookie 会话收敛已落地；部署 runbook 已落地；本地真实 zeus 栈与 k3s43 HTTPS 环境验收记录见 runbook）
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
- 后端已实现（issue #23）：`manage-service/internal/app/auth/oidc.go`（discovery、PKCE、AES-256-GCM 加密 Cookie state/nonce/verifier、验签、JIT/绑定、back-channel）、`oidc_logout.go`（RP 发起登出与无 fragment 中转）与 `internal/transport/http/parity/oidc.go`（`GET /api/v1/auth/oidc/status|login|callback|logout|logout/callback`、`POST /api/v1/auth/oidc/backchannel-logout`）。
- 配置 `AUTH_OIDC_*`：见 `internal/conf/config.go`（enabled / issuer_url / client_id / client_secret 仅 env / redirect_url / scopes / email_claim / link_by_email / login_redirect / post_logout_redirect；原 admin_claim(_value) 已按 Q2 移除）。
- 会话存储：`user_sessions` 数据库表（多副本共享、可吊销）。记录登录来源与 OIDC `iss/sub/sid/jti`，back-channel 按 `sid` 精确吊销对应 OIDC 会话，保留其他设备与本地口令会话；会话签发/写入 DB 失败时登录 fail-closed。
- **前端已接**：`Login.vue` 改为「统一身份登录（SSO）」主入口 + 分隔线「或使用本地账号」+ 本地表单兜底（未启用 OIDC 时原样）；新增两个独立全屏过渡页：发起页 `/#/manage/sso/redirect?redirect=…`（250ms 后跳 IdP，可取消改用本地账号）与回调页 `/#/manage/sso/callback?redirect=…` 或 `?sso_error=<code>`（恢复会话→成功提示→回深链；失败展示中文文案 +「重新使用统一身份登录」/「使用本地账号登录」）；`Login.vue` 仍保留旧 `?sso_error=` 横幅兼容；`ManageLayout.vue` 提供「退出统一身份」菜单项；`redirectToLogin()` 保留当前深链；需以 `VITE_AUTH_MODE=cookie` 构建。
- 路由为 hash 模式（`src/router/index.js:273-274` `createWebHashHistory()`）。
- 回调统一落到 SSO 回调页：成功 302 `/#/manage/sso/callback?redirect=<return_to 或 AUTH_OIDC_LOGIN_REDIRECT>`（URL 不含 token），失败 302 `/#/manage/sso/callback?sso_error=<白名单 code>`（`state` 已验真时附带 `redirect`，供重试保留深链；原始细节只进服务端日志）；拒绝重复 `state`/`code` 参数；IdP `error` → `idp_error`。
- state 为 AES-256-GCM 加密 HttpOnly Cookie（Q1，`oidc.go`）：按 state 派生 Cookie 名（`manage_oidc_state_<hash16>`，并发登录互不覆盖），TTL 10 分钟，回调即清除；内容含 `state/nonce/verifier/redirect_uri/return_to/created_at`，回调换票只用 state 内 `redirect_uri`；全副本共享 `AUTH_JWT_SECRET` 派生密钥。
- `redirect_uri`：显式 `AUTH_OIDC_REDIRECT_URL` 优先；否则请求 origin 命中 `AUTH_OIDC_PUBLIC_ORIGINS` 白名单才推导 `<origin>/api/v1/auth/oidc/callback`，未命中 400 + `redirect_origin_not_allowed` 日志。
- OIDC 强制 cookie 模式：`AUTH_COOKIE_ENABLED=false` 时 `OIDCEnabled=false`（`status.enabled=false`）并打印配置告警。

#### B. bianque（bianque + bianque/web，存量，迁移/退役评估中）
- `bianque/internal/auth/oidc.go`：自带 discovery/JWKS/PKCE 客户端（`OidcClient`），`BeginLogin(ctx, redirectURI, clientID)`、`CompleteLogin(...)`（返回 issuer/sub/username/clientID/groups）；handler 在 `biz/handler/bianque/bianque_api.go`，路由 `biz/router/bianque/bianque.go:258-261`。
- state/nonce/verifier/redirect_uri 存 AES-256-GCM 加密 HttpOnly Cookie（Q1）：按 state 派生 Cookie 名（`bianque_oidc_state_<hash16>`，并发登录互不覆盖），全副本共享 `auth.jwt_secret` 派生密钥；回调换票使用 state 内保存的 `redirect_uri`。
- `redirect_uri`：显式 `auth.oidc.redirect_url`（env `BQ_AUTH_OIDC_REDIRECT_URL`）或 `public_origins`（env `BQ_AUTH_OIDC_PUBLIC_ORIGINS`）白名单推导；未命中 400 + `redirect_origin_not_allowed` 日志；回调换票只用 state 内保存值。
- 登录弹框改为「企业账号登录（SSO）」主入口 + 分隔线「或使用本地账号」+ 本地「登录 / 注册」Tabs（未启用 OIDC 时原样）；点击 SSO 进 `#/sso/redirect?return_to=<当前 console URL>` 全屏发起过渡页（250ms 后跳 IdP，可取消并打开本地登录框）；回调统一落 `#/sso/callback?sso_code=…&return_to=…` 全屏回调页（`POST /api/v1/auth/oidc/exchange` 同源自动携带绑定 Cookie `bianque_oidc_exchange`，一次核销 → 落 JWT 回 return_to；失败 `?sso_error=<白名单 code>` 展示中文文案与重试/本地登录）；旧 query `?sso_code=` / `?sso_error=` 入口由 `normalizeLegacySsoQuery` 归一为 hash 路由兼容；`logout()` 调 `POST /api/v1/auth/logout` 后再清 localStorage。
- 回调 302 `<console_redirect>#/sso/callback?sso_code=<一次性码>&return_to=<encoded>`（不再带 token/错误原文）；一次性码服务端只存 hash、TTL 60s、一次核销、绑定发起登录浏览器；新增 `/api/v1/auth/oidc/backchannel-logout`（验签 + 按 `sid` 精确吊销，缺 sid 按 `(iss, sub)` 降级）与服务端登出 `POST /api/v1/auth/logout`。token 携带 `jti/iss/sid` claim；新增表 `bq_oidc_session`、`bq_oidc_exchange_code`、`bq_oidc_logout_jti`、`bq_revoked_token_jti`。
- 配置 `auth.oidc.*`（`internal/conf/config.go`）+ `BQ_AUTH_OIDC_{ISSUER,CLIENT_ID,CLIENT_SECRET}` env 覆盖；`username_claim` 缺省 `preferred_username`（回落 email→sub）、`auto_link` 缺省 false、`console_redirect`、`team_sync` 读 `groups` claim。身份绑定已改 `(oidc_issuer, oidc_sub)` 联合唯一索引；统一绑定函数在写入前校验 `auto_link`/管理员/禁用/已绑并条件更新（Q2 加固已落地）。

#### C. zeus 侧前提（来自 zeus 对接标准）
- code + PKCE S256、`client_secret_basic` / `client_secret_post`、RS256 id_token、discovery、endsession、back-channel logout。
- claim：`sub`（用户 ID 十进制字符串）；`profile` → `preferred_username`、`nickname`；`email` → `email`。**没有 `groups`、角色、部门 claim**（`phone_number` 只在 userinfo）。
- 身份主键 `(iss, sub)`（OIDC Core §5.7）：`sub` 是十进制用户 ID，不同 issuer/环境可能撞号。
- `post_logout_redirect_uri` 目前按客户端 `redirect_uris` 校验（zeus `auth-edge/sso/internal/logic/endsession.go`），且 zeus `ValidRedirect` 拒绝含 `#`、`\` 的地址——不能直接登记 manage 的 hash 登录页 `/#/manage/login`，必须经无 fragment 的中转端点。`backchannel_logout_uris` 要求公网 HTTPS。
- back-channel logout token：`typ=logout+jwt`、`aud=client_id`、`iss`、`iat`、`exp`、`jti`、`events`、`sid`（zeus 必发，按 RP 隔离的会话标识）；`sub` 可能缺失；**禁止 `nonce`**。
- `redirect_uri` 逐字精确匹配（含协议 / 主机 / 端口 / 路径 / 查询串）。

### 1.2 问题清单

| # | 问题 | 证据 | 影响 |
|---|---|---|---|
| P1 | ✅ manage 前端没有 SSO 入口与回调落地 | `manage-frontend/src/pages/manage/Login.vue`、`src` 无 OIDC 引用 | manage 控制台无法使用 OIDC 登录 |
| P2 | ✅ 回调把 JWT 拼进 `#oidc_token=` | `parity/oidc.go:75` | token 进 URL / 浏览器历史；与 hash 路由冲突；cookie 模式多余暴露 |
| P3 | ✅ OIDC 不强制 cookie 模式，storage 模式无消费方 | `middleware/session.go:34`、`oidc.go` | 同一登录入口存在两种会话语义，行为不可预期 |
| P4 | state 曾存进程内 map（✅ 已解决：Q1 改 AES-256-GCM 加密 Cookie，按 state 派生 Cookie 名；一次性语义见 §5.2） | manage `app/auth/oidc.go`；bianque `internal/auth/oidc.go` | 多副本 / 滚动发版回调错副本即失败；并发登录互相覆盖 |
| P5 | ✅ `redirect_uri` 管理缺失：manage 静态单值、bianque 由 Host 推导 | `AUTH_OIDC_REDIRECT_URL`；`bianque_api.go:3762-3770` | 多入口下 400；Host 可注入；与 zeus 精确白名单容易漂移 |
| P6 | ✅ 错误处理差：manage JSON 报错、bianque 原文 `err.Error()` 进 URL | `parity/oidc.go`、`bianque_api.go:3734` | 用户看到 JSON / 泄漏内部信息；无统一错误码与文案 |
| P7 | ✅ 深链与回跳丢失；return_to 无校验 | `AUTH_OIDC_LOGIN_REDIRECT` 缺省 `/`；bianque 无 return_to | 登录后落首页，进不了原页面 |
| P8 | 账号映射过宽（✅ Q2 已收紧：email 自动绑定缺省关、admin claim 移除、身份主键改 `(iss, sub)`；bianque `auto_link` 默认关 + 绑定前校验/条件更新） | manage `oidc.go`；bianque `user_svc.go` | zeus 不声明 email 已验证、不发角色/groups claim ⇒ 接管超管 / 同步永远为空 |
| P9 | ✅ 登出链不完整：无 RP 发起登出；bianque 无 back-channel 与服务端吊销 | `authStore.ts` `logout()`；bianque 无 backchannel 路由 | zeus 登出后 bianque 会话仍有效；用户退出未联动统一身份 |
| P10 | ✅ 回调经 `?token=` 传递 token（bianque） | `bianque_api.go:3734` | JWT 落 URL 查询串（历史、日志、Referer） |

**2026-12-18 评审修复已落地（P0/P1）**：① manage 会话改 `user_sessions` 数据库共享存储（多副本校验/吊销一致，登出/禁用/back-channel 即时删行）；② bianque `LoginOidc` 统一为单一绑定函数，写入前检查 `auto_link`/管理员/禁用/已绑并条件更新，并发建号冲突分支不再绕过开关；③ 两仓身份主键改为 `(iss, sub)`（新增 `oidc_issuer`、联合唯一索引、存量迁移）；④ state Cookie 按 state 派生 Cookie 名（并发登录隔离）+ 一次性语义按 §5.2 修正；⑤ manage 新增无 fragment 登出中转端点 `/api/v1/auth/oidc/logout` 与 `/logout/callback`；⑥ manage back-channel 按 `sid` 精确吊销 OIDC 会话并收紧 `typ/aud/iat/jti/nonce/events` 校验（`jti` 跨副本去重）；⑦ 两仓 `redirect_uri` origin 白名单 + state 保存 `redirect_uri`/`return_to` + 错误码 302 + 回调不再把 token/错误原文放 URL；manage 强制 cookie 模式，manage-frontend 登录页/深链/退出统一身份已接；⑧ bianque 一次性 `sso_code`（绑定发起登录浏览器 Cookie）+ exchange 端点 + back-channel（按 sid 精确吊销）+ 服务端登出 + 前端 sso_code 交换/错误文案。

## 2. 目标与设计原则
### 2.1 目标
1. 两个控制台都能在登录页一键走 zeus 统一身份登录，本地账号作为回落，未启用 OIDC 时登录面零变化。
2. 配置单一口径、逐项白名单（issuer / 回调 / 回跳 / 入口 origin），Secret 只在部署 secret 中出现。
3. 跳转链授权上下文用跨副本共享密钥加密的 HttpOnly Cookie 承载（Q1），回调落地不再把 token 放 URL，支持多副本与深链回跳。
4. 错误可读、可定位：统一错误码 + 前端文案；原始细节只进服务端日志。
5. 身份映射收紧到 `(iss, sub)`：不按未验证 email 自动绑定、不凭 claim 自动升超管。
6. 登出链闭环：本地登出、RP 发起登出（无 fragment 中转）、zeus back-channel 按 `sid` 精确吊销三件套。

## 2.2 设计原则
- **授权上下文由加密 Cookie 持有**：state 与 redirect_uri 绑定、回调即清除 Cookie（浏览器侧单次）+ IdP 授权码一次性；不设服务端 state 记录，回调不信任 query 里的任何绑定值。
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
| redirect_uri | `AUTH_OIDC_REDIRECT_URL` / `AUTH_OIDC_PUBLIC_ORIGINS` | `auth.oidc.redirect_url` / `auth.oidc.public_origins`（`BQ_AUTH_OIDC_REDIRECT_URL` / `BQ_AUTH_OIDC_PUBLIC_ORIGINS`） | 显式 `REDIRECT_URL` 最高优先；否则请求 origin 命中 `PUBLIC_ORIGINS` 白名单才推导回调地址（§3.2，已落地） |
| 允许入口 origin | **新增** `AUTH_OIDC_PUBLIC_ORIGINS` | **新增** `BQ_AUTH_OIDC_PUBLIC_ORIGINS` | 逗号分隔 origin；与 zeus 回调白名单一一对应 |
| scopes | `AUTH_OIDC_SCOPES`（缺省 `openid,profile,email`） | `auth.oidc.scopes`（缺省同） | 固定 `openid profile email`；不请求 phone |
| 账号/显示名 claim | `AUTH_OIDC_EMAIL_CLAIM` | `auth.oidc.username_claim` | email 用 `email`；显示名 `preferred_username` → `nickname` → email local-part → `oidc-<sub>` |
| email 自动绑定 | **新增** `AUTH_OIDC_LINK_BY_EMAIL`（缺省 false） | `auth.oidc.auto_link`（改为缺省 false） | 仅显式开启允许；超管 / 已绑他 sub / 禁用账号一律拒绝 |
| 默认落地 | `AUTH_OIDC_LOGIN_REDIRECT`（保留作缺省） | `auth.oidc.console_redirect`（缺省 `/console/`） | 有合法 return_to 用 return_to，否则用缺省 |
| 回跳白名单（return_to） | 站内相对路径（以 `/` 开头、非 `//`） | 同 | 服务端校验，非法丢弃回落缺省 |
| 登出后回跳 | `AUTH_OIDC_POST_LOGOUT_REDIRECT`（缺省由 RedirectURL 同源推导 `<origin>/api/v1/auth/oidc/logout/callback`） | **新增** `auth.oidc.post_logout_redirect` | 向 zeus 登记的 `post_logout_redirect_uri` 为无 fragment 中转端点；校验 logout state 后本地 302 `/#/manage/login`（manage 已落地） |
| back-channel 端点 | `/api/v1/auth/oidc/backchannel-logout`（已有，按 sid 精确吊销） | 同路径（已落地，按 sid 精确吊销） | 公网 HTTPS 可达（zeus 要求） |
| 会话模式 | OIDC 要求 `AUTH_COOKIE_ENABLED=true`（已落地：关闭时 `OIDCEnabled=false` + 配置告警）；manage-frontend 需以 `VITE_AUTH_MODE=cookie` 构建 | localStorage/Bearer（现状） | manage：非 cookie 则 OIDC 不可用；`.env.release` 已是 cookie，`.env.development` 为 storage 需显式覆盖；bianque：见 §5.3 |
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
| `redirect_uris` | `<origin>/api/v1/auth/oidc/callback` + `<origin>/api/v1/auth/oidc/logout/callback`（白名单每个 origin 各一条；zeus 暂按 `redirect_uris` 校验 `post_logout_redirect_uri`） | `<origin>/api/v1/auth/oidc/callback`（白名单每个 origin 一条） |
| `post_logout_redirect_uri` | `<origin>/api/v1/auth/oidc/logout/callback`（无 fragment 中转端点；**不得**直接登记 `/#/manage/login`，zeus `ValidRedirect` 拒绝 `#`） | `<origin>/console/`（无 fragment） |
| `backchannel_logout_uri` | `<origin>/api/v1/auth/oidc/backchannel-logout`（HTTPS） | 同左 |
| scopes | `openid profile email` | `openid profile email` |
| PKCE | 必须 S256 | 必须 S256 |
| client_secret | 32–256 字节随机（`openssl rand -hex 32`），仅存部署 secret | 同左 |

- **每应用独立客户端**：吊销 / 审计 / 轮换互不影响；不给一个 client 混挂多个应用的回调。
- **post_logout 现状**：zeus 当前把 `post_logout_redirect_uri` 按 `redirect_uris` 校验，过渡期把登出中转 URI 也加入 `redirect_uris`；zeus 侧如新增独立 `post_logout_redirect_uris` 字段则迁移（见 §10 依赖）。zeus `ValidRedirect` 明确拒绝含 `#`/`\` 的地址，hash 路由登录页只能作为中转后的本地 302 目标，不能作为登记值。
- **secret 轮换**：zeus 侧生成新 secret → 更新 TuxBuddy 部署 env/Secret → 滚动重启 → 旧 secret 失效；客户端 secret 失败锁定 5 次/15 分钟，轮换窗口内避免用错值探测。
- **issuer 与 discovery 可达**：TuxBuddy 服务端（非浏览器）必须能访问 `<issuer>/.well-known/openid-configuration`、JWKS、token 端点；反向代理形态下 issuer 必须与用户访问的 origin 同源一致。

### 3.4 需要废弃 / 调整的配置
- manage：`AUTH_OIDC_ADMIN_CLAIM` / `AUTH_OIDC_ADMIN_CLAIM_VALUE` 已移除（不再解析，不按 claim 提权）；`AUTH_OIDC_LINK_BY_EMAIL`（缺省 false）已落地；`AUTH_OIDC_POST_LOGOUT_REDIRECT`、`AUTH_OIDC_PUBLIC_ORIGINS` 已落地；`AUTH_OIDC_ENABLED=true` 且 `AUTH_COOKIE_ENABLED=false` → `OIDCEnabled=false`（`status.enabled=false`）+ 配置告警已落地；manage-frontend OIDC 需要 `VITE_AUTH_MODE=cookie` 构建（`.env.release` 已是 cookie，`.env.development` 默认 storage 需覆盖）。
- bianque：`team_sync` 对 zeus 不可用（无 `groups` claim）→ 保持缺省关闭并注明；`auto_link` 缺省已改为 false，且绑定函数在写入前校验管理员/禁用/已绑（§5.6）；新增 `public_origins` / `redirect_url` 配置（env `BQ_AUTH_OIDC_PUBLIC_ORIGINS` / `BQ_AUTH_OIDC_REDIRECT_URL`）。

## 4. 登录页面与 SSO 过渡页设计

### 4.1 信息层级（两端一致）

- **登录页以 SSO 为主入口**：仅 `GET /api/v1/auth/oidc/status` 返回 `enabled=true` 时渲染「**统一身份登录（SSO）** / 企业账号登录（SSO）」主按钮 + 一句「使用企业统一身份账号登录」副文案；下方分隔线「或使用本地账号」保留本地账号入口（manage 账号密码表单；bianque 登录/注册 Tabs）。
- OIDC 关闭 / status 探测失败：不渲染 SSO 区块与分隔线，登录面与旧版完全一致（本地登录零影响）。
- 登录页旧 `?sso_error=<code>` 横幅保留作兼容兜底；新流程错误由回调页承接。

### 4.2 独立 SSO 发起过渡页与回调落地页

- **发起过渡页**：点击 SSO 先进入全屏过渡页（manage `/#/manage/sso/redirect?redirect=…`；bianque `#/sso/redirect?return_to=…`），展示品牌 + spinner +「正在前往统一身份登录 / 即将跳转到企业统一身份认证平台，请稍候…」+「取消，改用本地账号」；约 250ms 后整页跳 `/api/v1/auth/oidc/login`（带 `redirect` / `return_to`）。取消回到登录页并保留深链 / 打开本地登录弹框。
- **回调落地页**：供成功后恢复/交换与失败展示统一状态（manage `/#/manage/sso/callback`；bianque `#/sso/callback`）：
  - working：spinner +「正在完成统一身份登录」+「正在确认身份并建立会话，请稍候…」；
  - success：成功图标 +「登录成功」+「正在进入控制台…」，约 350ms 后进入 `redirect`/`return_to`（非法/缺失回落默认落地）；
  - error：错误图标 +「统一身份登录未完成」+ 白名单错误码文案（§4.3）+ 小字错误码 + 主按钮「重新使用统一身份登录」（保留 redirect/return_to）/ 次按钮「使用本地账号登录」；
  - 可访问性：working/success 用 `role=status`，error 用 `role=alert` + `aria-live=assertive`；支持 `prefers-reduced-motion`；窄屏卡片自适应。
- 视觉沿用各自登录视觉：manage 复用登录页全屏底图 + TuxBuddy logo + 白色 420px 卡片；bianque 用 BianqueMark + Ant Design 卡片。

### 4.3 manage 控制台登录页（`/#/manage/login`）
- **status 探测**：onMounted 调 `GET /api/v1/auth/oidc/status`；返回前不渲染 SSO 按钮（防闪现）；失败静默禁用。
- **点击**：进入 `/#/manage/sso/redirect`（保留 `redirect` 站内路径如 `/manage/instances/1?tab=overview`，不含域名）。
- **成功态**：后端种 Cookie 后 302 `/#/manage/sso/callback?redirect=<return_to 或 AUTH_OIDC_LOGIN_REDIRECT>`；回调页 `restoreSession({redirectOnFail:false})`（`/api/v1/auth/me`）恢复用户后 `router.replace(redirect)`；与本地登录一致执行 `resetProjectScope()` 语义。
- **错误态**：302 `/#/manage/sso/callback?sso_error=<code>` → 回调页错误态（原始细节仅服务端日志）。
- **深链保留**：`redirectToLogin()` 跳登录页时把当前 `#/manage/...` 路径作为 `redirect` 带上；本地登录与 SSO 登录均回原页。
- 已登录 zeus 会话时 authorize 直接发码，用户无感返回（符合预期）。

### 4.4 bianque 登录弹框与过渡页
- 登录弹框：SSO 主按钮（`SafetyCertificate` 图标）+ 副文案 + 分隔线 + 本地「登录 / 注册」Tabs；匿名入口与对话内「暂不登录」保留。点击 SSO 进入 `#/sso/redirect?return_to=<当前 console URL>`。
- 回调：后端统一 302 `<console_redirect>#/sso/callback?sso_code=<一次性码>&return_to=<encoded>`；回调页调 `POST /api/v1/auth/oidc/exchange`（绑定 Cookie 自动携带，一次核销）→ 落 JWT/身份 →「登录成功」→ 回到 `return_to`（仅允许 `/console` 同源路径，否则 `#/sessions`）。
- 失败：`#/sso/callback?sso_error=<code>` 展示回调页错误态；「重新使用统一身份登录」进 `#/sso/redirect`（保留 return_to）；「使用本地账号登录」回 console 原视图并打开本地登录弹框。
- 兼容：旧版后端把 `?sso_code=` / `?sso_error=` 放 search query 时，启动阶段 `normalizeLegacySsoQuery()` 归一为 `#/sso/callback?…` 并清理 query。
- 登出入口提供「退出登录」（`POST /api/v1/auth/logout` 服务端吊销 jti/sid）与可选的「退出统一身份」（§5.4）。

### 4.3 统一错误码（URL 只带 code）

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
浏览器(控制台)            manage-service(或 bianque)             zeus(OP)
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
  │                                     │ 建会话（manage: DB 共享 Cookie 会话；bianque: 一次性 sso_code）
  │◀── 302 /#/manage/dashboard（manage：无 token 在 URL）             │
  │ GET /api/v1/auth/me（cookie）/ 交换 sso_code → 身份恢复            │
```

### 5.2 授权上下文（state）与多副本
- 上下文内容：`state`、`nonce`、`verifier`（PKCE）、`redirect_uri`（登录时选定）、`return_to`（校验后的站内路径）、`created_at`（bianque 另存 `client_id`）。回调换票只用 state 内 `redirect_uri`，成功回跳用 state 内 `return_to`（非法丢弃回落缺省落地）。
- 存储（**已移除进程内 map；Q1 定案：B 加密 Cookie**）：
  - **采用 B（AES-256-GCM 加密 Cookie）**：HttpOnly + SameSite=Lax + Secure(按请求 scheme) + `Path=/api/v1/auth/oidc`，TTL 10 分钟；Cookie 名按 state 派生：`manage_oidc_state_<sha256(state) 前 8 字节 hex>` / `bianque_oidc_state_<…>`（兼容旧固定名 `manage_oidc_state` / `bianque_oidc_state` 读取与清理）；内容为上述字段的密文（AAD 做域分隔）。回调按 query `state` 定位对应 Cookie、解封、TTL 校验、与 query `state` 恒定时间比对，并清除该 flow 的 Cookie。
  - **不选 A（Redis）的原因**：manage 的 Redis 是可选项（默认关闭、fail-open 写穿），bianque 的 Redis 仅 cluster 的 timertask 使用、未接入鉴权 handler；两仓均已有可跨副本共享的密钥（manage `AUTH_JWT_SECRET`、bianque `auth.jwt_secret`，cluster 下强制显式共享，manage 开发缺省密钥时 OIDC 停用）。加密 Cookie 无新增部署依赖，多副本只需密钥一致。
  - 密钥派生：`SHA-256(域分隔串 || 共享密钥)` → AES-256-GCM；密钥轮换后在途 state 立即失效（重登即可）。
- **并发登录策略**：同浏览器多标签页同时登录时各自生成独立 state 与独立 Cookie 名，互不覆盖；旧标签页回调只清除自己的 Cookie，不会清掉新登录的 state。若两标签页均完成回调，后完成者建立/覆盖当前浏览器会话（以最后一次成功登录为准）。
- **一次性语义（已按实现修正）**：回调即清除该 flow 的 state Cookie（浏览器侧单次）+ IdP 授权码一次性（重放同一 `code` 换票失败）；无服务端 state 记录。缺失 / 过期 / 篡改 / state 不一致 / 密钥不一致 → `state_invalid`；**保留原 Cookie 重放同一回调** → state 校验通过但换票被 IdP 拒绝 → `exchange_failed`，且**不能建立新会话**。严格「state 服务端单次消费」需共享消费记录，与 Q1 不选共享 state 存储的定案冲突，不采用；验收以「重复回调不能建立新会话」为准。
- 回调只用 state 中的 `redirect_uri` 与 `return_to`，忽略 query 中任何额外绑定参数；拒绝重复参数（`state`、`code` 出现多次 → 错误码）。

### 5.3 回调落地与凭据传递
- **manage（唯一支持形态：cookie 会话）**：
  - 回调：校验并清除 state Cookie → 换票验签 → 映射用户 → `IssueSessionCookies`（写 `user_sessions`，含 `iss/sub/sid/jti`；写库失败 fail-closed）→ 302 `/#<return_to 或 /manage/dashboard>`。
  - 会话记录存数据库 `user_sessions`（多副本共享）；签发/校验/吊销不再依赖进程内实例亲和。
  - 回调 302 `/#<return_to 或 AUTH_OIDC_LOGIN_REDIRECT>`（缺省 `/manage/dashboard`），URL 不含 token（已删除 `#oidc_token=`）；错误 302 登录页 `?sso_error=<白名单 code>`。OIDC 强制 cookie 模式（`AUTH_OIDC_ENABLED=true` 且 `AUTH_COOKIE_ENABLED=false` → 不启用 + 配置告警）；manage-frontend 需以 `VITE_AUTH_MODE=cookie` 构建。
- **bianque（一次性交换码替代 URL token，已落地）**：
  - 回调：校验并清除 state Cookie → 换票验签 → `LoginOidc`（token 携带 `jti/iss/sid`）→ 生成一次性 `sso_code`（随机 256-bit，服务端 `bq_oidc_exchange_code` 只存 hash、TTL 60 秒、原子一次核销）→ 302 `<console_redirect 或 return_to>?sso_code=<code>`。
  - **`sso_code` 必须绑定发起登录的浏览器**：回调阶段同时种下独立 HttpOnly 绑定 Cookie（随机值，`Path=/api/v1/auth/oidc/exchange`，SameSite=Lax，短 TTL），`sso_code` 记录关联该绑定值；交换接口要求同浏览器携带的 Cookie 与记录一致才兑换，防止交换码泄漏后被其他浏览器兑换。
  - 前端：`bootstrap()` 读 `sso_code` → `POST /api/v1/auth/oidc/exchange {code}`（携带绑定 Cookie）→ 拿到 `{token, role, username}` → 落 localStorage → `replaceState` 清掉 query；交换失败按错误码展示。
  - 长期目标：与 manage 对齐为 HttpOnly cookie 会话（BFF），届时退役 localStorage token。
- 回调错误：统一 302 到登录页/落地页 + `sso_error=<code>`（§4.3）；仅在 `console_redirect` 本身非法时返回纯文本 500。

### 5.4 登出链
- **本地登出（保持/补齐）**：manage `POST /api/v1/auth/logout`（吊销数据库会话 + 清 cookie，已有）；bianque 已新增 `POST /api/v1/auth/logout`：按 token 的 `jti` 加入黑名单并吊销 OIDC `sid` 会话，幂等且无 token/无效 token 仍返回成功；前端 `logout()` 调用后清 localStorage。
- **「退出统一身份」（manage 已落地中转端点）**：浏览器顶层先访问 `GET /api/v1/auth/oidc/logout`：先清本地会话（吊销 `manage_session` 对应 DB 会话 + 清 cookie，携带 Bearer 也吊销），生成随机 logout state 写入 HttpOnly Cookie（`manage_oidc_logout_state`，`Path=/api/v1/auth/oidc`，TTL 10 分钟），再 302 到 zeus discovery 的 `end_session_endpoint`：
  `?client_id=<client_id>&post_logout_redirect_uri=<登出中转端点>&state=<随机>`
  - `post_logout_redirect_uri` 必须是无 fragment 的 `<origin>/api/v1/auth/oidc/logout/callback`（由 `AUTH_OIDC_POST_LOGOUT_REDIRECT` 显式配置或从 RedirectURL 同源推导；配置含 `#`/`\` 直接拒绝——zeus `ValidRedirect` 不接受 fragment，不能登记 `/#/manage/login`）。过渡期该地址同时加入 zeus 客户端 `redirect_uris`。
  - zeus 销毁 SSO 会话、异步 back-channel 通知、302 回中转端点（带 `state`）；manage `GET /api/v1/auth/oidc/logout/callback` 清除 logout state Cookie、常量时间校验 query state 与 Cookie 一致（缺失/不一致 4xx 且不清本地会话），通过后再次清理本地会话 Cookie 并 302 本地 `/#/manage/login`。
  - 当前不保存 IdP `id_token`，因此不带 `id_token_hint`；若后续保存 `id_token_hint`，必须按 zeus 对接标准 §4.3 改用 **POST 表单**提交，禁止把 JWT 放进 URL。
- **Back-channel（zeus 主动推）**：
  - manage（已落地）：`POST /api/v1/auth/oidc/backchannel-logout`；校验 `typ=logout+jwt`、RS256 签名、`iss`、`aud` 含本 `client_id`、`exp`/`iat`、`events` 含 backchannel-logout、`jti` 非空且跨副本去重（`oidc_logout_jtis` 表，重放幂等无副作用）、`nonce` 必须不存在。吊销按 `sid` 精确匹配 `user_sessions`（`source=oidc AND oidc_issuer=iss AND oidc_sid=sid`）并联动吊销该会话登录时签发的 JWT（`token_jti`）；其他设备 OIDC 会话与本地口令会话保留。仅当 logout token 缺 `sid` 时按 `(iss, sub)` 降级吊销该用户的 OIDC 会话（仍保留本地口令会话）。未知会话幂等成功。
  - bianque（已落地）：`POST /api/v1/auth/oidc/backchannel-logout`；校验 `typ=logout+jwt`/RS256/`iss`/`aud`/`iat`/`exp`/`events`/`jti`/禁 `nonce`，`jti` 跨副本去重（`bq_oidc_logout_jti`），按 `sid` 标记 `bq_oidc_session` 吊销（缺 sid 按 `(iss, sub)` 降级），中间件按 token 的 `sid` claim 拒绝已吊销会话，保留其他设备与本地口令会话。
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
  - bianque：`bq_user` 新增可空 `oidc_issuer`，与 `oidc_sub` 建联合唯一索引 `uk_bq_user_oidc_identity`；编号迁移 0008（跳过较新上游已占用的 6/7）删除旧单列唯一索引 `idx_bq_user_oidc_sub`（否则跨 issuer 同 sub 仍被拦）。
  - **存量数据迁移**：manage `RepairData.backfillUserOIDCIssuer` 把旧模型空串 `oidc_sub=''` 归一为 NULL；旧非唯一索引下的重复 `sub` 保留最早一行、其余解除绑定并记日志；按 `AUTH_OIDC_ISSUER_URL` 回填 `oidc_issuer`（未配置 issuer 时跳过并告警，需带配置执行迁移/重启补齐）。bianque 启动时 `repo.BackfillOidcIssuer` 按 `auth.oidc.issuer` 回填空 issuer 行（幂等，已有 issuer 不改写）。两者均为单 issuer 部署迁移口径。
- **首次登录（Q2 已定案）**：默认 **JIT 建普通用户**（manage：随机 bcrypt 口令不可本地登录；bianque：role=user、无口令）。**不按 email 自动绑定已有本地账号**（zeus 不声明 email 已验证，manage 原先 email 匹配即绑定并可被 claim 升超管 ⇒ 接管面；现已收口）：
  - manage：`upsertOIDCUser` 第 2 步配置门控 `AUTH_OIDC_LINK_BY_EMAIL`（**缺省 false**）；开启时也只允许绑定普通 active 且未绑定的账号——超管、已绑其他身份、禁用账号一律拒绝；绑定走条件更新 `WHERE id=? AND oidc_sub IS NULL AND is_super_admin=false AND status=active`（防并发覆盖，0 行时按身份回读）。JIT 建号撞唯一索引时回读同身份（并发首登幂等）。`AUTH_OIDC_ADMIN_CLAIM(_VALUE)` 不再解析（不按 claim 提权）。
  - bianque：`auth.oidc.auto_link` 缺省 false（冲突即拒）；**统一绑定函数 `bindOidcAccount`** 在写入前校验：`auto_link` 开启、非管理员（`role != admin`）、未禁用、未绑定他身份；写入走条件更新 `WHERE id=? AND oidc_sub IS NULL AND disabled_at IS NULL AND role <> 'admin'`（0 行时同身份并发登录回读，否则冲突）。并发建号冲突分支先回读身份，再走同一绑定函数（不再绕过 `auto_link`/管理员/禁用校验）。禁用检查先于写入，绝不产生「登录失败但绑定已落库」。
  - 需要绑定的存量账号由管理员在控制台显式绑定 `sub`（或显式开启 link_by_email / auto_link）。
  - 禁用账号（`status != active` / `DisabledAt != nil`）在 manage 与 bianque 均拒绝，JIT 不重建、不重新激活。
- **角色**：zeus 不发角色 / groups claim ⇒ 不做 SSO 自动超管 / 自动入队；manage 首个超管走本地初始化账号，后续角色在控制台分配；bianque `team_sync` 对 zeus 留空（关闭）。
- **显示名 / 用户名**：`preferred_username` 优先 → `nickname` → email local-part → `oidc-<sub 前 12 位>`；冲突退避沿用现有 `uniqueOIDCUsername`。
- **禁用账号**：`status != active` → 拒绝（`account_disabled`），JIT 不重建、不重新激活。
- **会话身份元数据**：OIDC 登录建立的服务端会话记录 `source=oidc`、`oidc_issuer`、`oidc_sub`、`oidc_sid`、`token_jti`；back-channel 按 `(issuer, sid)` 精确命中并吊销。

## 6. 接口与改动清单

### 6.1 manage-service

| 端点 / 文件 | 变更 |
|---|---|
| `GET /api/v1/auth/oidc/status` | ✅ 保持；`enabled` 计入「cookie 模式已开」条件（未开则 false） |
| `GET /api/v1/auth/oidc/login` | ✅ state/nonce/PKCE 加密进按 state 派生的 HttpOnly Cookie；接收 `redirect`（站内路径校验后存 `return_to`）；按 §3.2 选 `redirect_uri` 存入 state |
| `GET /api/v1/auth/oidc/callback` | ✅ 按 state 定位/解封/清除 Cookie → 换票验签（redirect_uri 用 state 内值）→ 按 `(iss, sub)` 映射用户 → DB Cookie 会话（带 OIDC 元数据，写库失败 fail-closed）→ 302 `/#/manage/sso/callback?redirect=<return_to 或 AUTH_OIDC_LOGIN_REDIRECT>`（无 fragment token）；拒绝重复 `state`/`code`；失败 302 `/#/manage/sso/callback?sso_error=<code>`（state 已验真时保留合法 `redirect`）；IdP `error` → `idp_error` |
| `GET /api/v1/auth/oidc/logout` | ✅ 新增：清本地会话（DB 会话 + Cookie + Bearer）→ 生成 logout state Cookie → 302 zeus `end_session_endpoint`（`client_id` + 无 fragment `post_logout_redirect_uri` + `state`） |
| `GET /api/v1/auth/oidc/logout/callback` | ✅ 新增：校验 logout state（常量时间）→ 清 logout state Cookie 与本地会话 → 302 `/#/manage/login` |
| `POST /api/v1/auth/oidc/backchannel-logout` | ✅ 收紧 `typ=logout+jwt`、`aud` 含本 `client_id`、`iat/exp`、`events`、`jti` 非空 + 跨副本去重（`oidc_logout_jtis`）、禁 `nonce`；按 `sid` 精确吊销 OIDC 会话及其 JWT（缺 sid 时按 `(iss, sub)` 降级，保留本地口令会话） |
| `internal/conf/config.go` | ✅ 已落地：`AUTH_OIDC_LINK_BY_EMAIL`（缺省 false）、`AUTH_OIDC_POST_LOGOUT_REDIRECT`、`AUTH_OIDC_PUBLIC_ORIGINS`、`AUTH_OIDC_LOGIN_REDIRECT` 缺省 `/manage/dashboard`、移除 admin claim |
| `internal/app/auth/oidc.go` | ✅ state 改 AES-256-GCM 加密 Cookie（Q1）+ 按 state 派生 Cookie 名 + 存 `redirect_uri`/`return_to`；身份映射 `(iss, sub)`（Q2）；origin 白名单 `resolveRedirectURI`；error code 映射（`oidc_errors.go`）；back-channel 校验/按 sid 吊销；OIDC 强制 cookie |
| `internal/app/auth/oidc_logout.go` | ✅ 新增：登出中转（discovery `end_session_endpoint`、post_logout 无 fragment 校验、logout state 校验） |
| `internal/app/auth/session.go` + `repo/db/dao/session.go` + `model/user_session.go` | ✅ 会话改数据库共享存储；记录 `source/iss/sub/sid/token_jti`；`RevokeSessionsByOIDCSID` / `RevokeSessionsByOIDCIdentity` 精确吊销；过期清扫/滑动续期 |
| `internal/repo/db/model/user.go` + `migrate.go` | ✅ 新增 `oidc_issuer` 与联合唯一索引 `uk_user_oidc_identity(oidc_issuer, oidc_sub)`（两列可空）；`RepairData.backfillUserOIDCIssuer` 存量归一/去重/回填；新增 `user_sessions`、`oidc_logout_jtis` 表 |
| `internal/transport/http/parity/oidc.go` | ✅ 回调带 OIDC 会话元数据、会话签发失败 fail-closed；回调无 fragment token / 错误码 302 / 去重复参数 / IdP error；✅ 登出中转端点 |
| `internal/transport/http/middleware/session.go` | ✅ `IssueSessionCookies` 透传会话元数据并返回错误（fail-closed） |

### 6.2 manage-frontend
- ✅ `src/pages/manage/Login.vue`：SSO 主按钮（`oidcStatus()` 判据，返回前不渲染）+ 副文案 + 分隔线「或使用本地账号」+ 本地表单（本地登录按钮在 SSO 启用时降为次按钮）+ 旧 `sso_error` 横幅兼容。
- ✅ 新增 `SsoShell.vue` / `SsoRedirect.vue` / `SsoCallback.vue` 与路由 `/manage/sso/redirect`、`/manage/sso/callback`：发起过渡页 250ms 跳转/取消回本地登录；回调页恢复会话、成功提示与失败错误态（重试/本地登录）。
- ✅ `src/manage/api/account.ts`：新增 `oidcStatus()`、`oidcLogoutUrl()`；`ManageLayout.vue` 增加 OIDC 启用时的「退出统一身份」菜单项。
- ✅ `src/manage/auth.ts`：`redirectToLogin()` 携带当前深链；`restoreSession({redirectOnFail:false})` 供回调页自行展示错误。`src/manage/oidc.ts` 统一错误码文案/`return_to` 校验/SSO 路由与地址。
- **构建前置**：OIDC 依赖 Cookie 会话恢复登录态，manage-frontend 必须以 `VITE_AUTH_MODE=cookie` 构建（`.env.release` 已是 cookie；`.env.development` 默认 storage，仅开后端 Cookie 时 storage 构建无法恢复 OIDC 登录）。
- ✅ 测试：`src/manage/oidc.test.ts`、`auth.test.ts`、`SsoPages.test.ts`（过渡页/回调页状态与操作）通过；`typecheck` 通过。

### 6.3 bianque
- ✅ 已落地：`internal/auth/oidc.go` state 改 AES-256-GCM 加密 Cookie + 按 state 派生 Cookie 名；回调换票用 state 里的 `redirect_uri`；`CompleteLogin` 返回 issuer；`internal/model/identity.go` + `repo/repo_user.go` 身份 `(iss, sub)` 联合唯一 + 迁移 0008 删旧索引 + 启动回填；`user_svc.go` 统一绑定函数（admin/disabled/auto_link/条件更新，并发分支不再绕过）。
- ✅ `biz/handler/bianque/bianque_api.go`：`OidcLogin` 走 origin 白名单 + `return_to`；`OidcCallback` 改一次性 `sso_code`（浏览器绑定 Cookie `bianque_oidc_exchange`）+ 白名单错误码；新增 `/api/v1/auth/oidc/exchange`、`/api/v1/auth/oidc/backchannel-logout`（按 sid 精确吊销）、`POST /api/v1/auth/logout`。
- ✅ `internal/conf/config.go` / `config_env.go`：新增 `public_origins`、`redirect_url` 与对应 env；`auto_link` 默认 false 已落地。
- ✅ `internal/auth/auth.go` + `oidc.go`：`VerifyLogoutToken`、`ResolveRedirectURI`、logout token 校验；中间件支持 `jti` 单令牌吊销与 `sid` OIDC 会话吊销。
- ✅ `internal/model/oidc.go` + `repo/repo_oidc.go` + 表注册：`bq_oidc_session`、`bq_oidc_exchange_code`、`bq_oidc_logout_jti`、`bq_revoked_token_jti`。
- ✅ `web/src/store/authStore.ts`、`LoginDialog.tsx`、`api/auth.ts`：`sso_code` 交换（浏览器绑定 Cookie）、错误码文案、服务端登出；新增全屏 `SsoRedirectPage` / `SsoCallbackPage`（`#/sso/redirect`、`#/sso/callback`）+ App hash 路由识别 + 旧 query 归一；登录弹框改为 SSO 主入口 + 分隔线 + 本地 Tabs。
- ✅ P2 cookie 会话：`internal/auth/cookie.go` + `auth.go`（Cookie/Bearer 双凭证、Bearer 优先、写方法 CSRF 双提交、tolerant 模式）；`internal/model/console_session.go` + `repo/repo_console_session.go` 表 `bq_console_session`（用户/角色/CSRF/source/issuer/sub/sid/jti/epoch/last_seen/expires_at）；`internal/service/identity/console_session.go` 会话创建/滑动续期/空闲与绝对过期/吊销；`biz/handler/bianque/bianque_api.go` 登录/注册/OIDC exchange 签发、改密轮换会话、登出按 jti/sid 吊销并删行清 Cookie；`internal/conf/config.go` `auth.cookie.*` 与 `BQ_AUTH_COOKIE_*` env；`web/src/api/client.ts` cookie 模式默认生产启用（令牌不落 localStorage，credentials include + CSRF header），SSE/分享页/overview 统一改造，新增 `client.cookie.test.ts`。

### 6.4 部署与文档
- `manage` 部署示例（k8s / compose）补 `AUTH_OIDC_*` 与 secret 挂载说明；`manage-frontend` 无需新增构建变量。
- ✅ zeus 客户端登记清单（§3.3）、部署配置、迁移与验收已落成 runbook：[2026-12-18-zeus-oidc-rollout-runbook.md](2026-12-18-zeus-oidc-rollout-runbook.md)。
- ✅ 部署配置示例已同步：manage-service `configs/nacos-config.yaml.example`、manage `configs/manage-service.yaml` / Helm `values.yaml`+`secret.yaml`+`deployment` / `docker/.env.example`+`compose.yaml` / `service-dist/configs/config.yaml.example` / `docs/config.md`+`deploy-docker.md`+`deploy-k8s.md`；manage-service YAML `auth.oidc.*` 接线补齐（此前仅 env 生效）并加配置单测；bianque 配置说明与 runbook 同步。

## 7. 分期实施

### P0（正确性与安全底线，可上线）
1. ✅ state 存储外置（AES-256-GCM 加密 Cookie；manage/bianque 均已移除进程内 map；按 state 派生 Cookie 名隔离并发登录）。
2. ✅ manage 会话改数据库共享存储（`user_sessions`，多副本校验/吊销一致）。
3. ✅ 身份主键 `(iss, sub)` 联合唯一 + 存量迁移（manage/bianque）。
4. ✅ 身份映射收紧：email 自动绑定缺省关；不做 admin claim 升超管；bianque auto_link 绑定前校验管理员/禁用/已绑 + 条件更新。
5. ✅ `redirect_uri` 来自 origin 白名单 + 存入 state；回调不再重算；修复 bianque Host 直取。
6. ✅ manage 回调去 `#oidc_token`、**OIDC 强制 cookie 模式**（cookie 关闭即 OIDC 禁用 + 告警）；错误码 302；`return_to` 深链。
7. ✅ manage 登录页 SSO 入口（status 驱动）+ 错误横幅 + 深链保留（前端需 `VITE_AUTH_MODE=cookie`）。
8. ✅ 测试：manage-service 单测（多副本会话、身份 `(iss,sub)`、back-channel sid/校验、登出中转、state Cookie、origin 白名单/return_to/错误码、cookie 关）与 manage-frontend 单测/typecheck 已绿；bianque 单测（`sso_code` 绑定/一次核销、sid 精确吊销、jti 登出、logout token 校验、迁移/路由/TS 契约）已绿。

### P1（登出闭环与 bianque 对齐）
1. ✅ manage back-channel 校验收紧（`typ/aud/iat/exp/jti/nonce/events`，按 sid 精确吊销 + jti 跨副本去重）；✅「退出统一身份」经无 fragment 中转端点（`/oidc/logout` + `/oidc/logout/callback`）。
2. ✅ bianque：一次性 `sso_code` 交换（**绑定发起登录的浏览器 Cookie**）、错误码、origin 白名单、back-channel 端点 + 按 sid 服务端吊销、服务端登出；回调 URL 不再带 token/错误原文。
3. ✅ zeus 登记清单与部署示例落地（含登出中转端点登记 `redirect_uris`）——见 [runbook](2026-12-18-zeus-oidc-rollout-runbook.md)；✅ 2026-12-18 本地真实 zeus 栈联调通过（manage/bianque 授权码 + PKCE、回调落地、回调重放拒绝、登出中转/服务端吊销）；✅ 2026-12-18 k3s43 zeus HTTPS 环境验收通过（真实 zeus back-channel 公网 IP 入口投递按 sid 吊销、manage 双副本跨副本会话/吊销、Playwright 浏览器页面 E2E、TLS 反向代理头修正，详见 runbook §9）。

### P2（收敛）
- ✅（P2）bianque 收敛到 HttpOnly cookie 会话（与 manage 同构）：`bq_console_session` 服务端会话表 + `bianque_session` HttpOnly/Secure/SameSite=Lax Cookie + `bianque_csrf` 双提交 + `X-CSRF-Token` 写方法校验；登录/注册/OIDC 一次性交换统一签发服务端会话，改密吊销旧会话并重签，登出按 jti/sid 吊销并删行清 Cookie；空闲 30m / 绝对 12h 可配。前端生产构建默认 cookie 模式（`VITE_AUTH_MODE=storage` 显式兜底，令牌不落 localStorage），SSE/分享页统一走 credentials+CSRF；`pnpm test`（129 files / 946 tests）与 `pnpm build` 通过。storage 模式仅保留本地账号路径（或随迁移退役）。
- 如 zeus 侧提供 groups / 角色 claim，再做组织/团队同步（当前明确不做）。

## 8. 验收清单
1. **零影响**：OIDC 未启用时，两控制台登录页与本地登录行为逐像素/逐接口不变（`status.enabled=false`）。
2. **manage 入口**：启用后 `/#/manage/login` 以「统一身份登录（SSO）」为主入口（分隔线下方保留本地账号表单）；点击先进入 `/#/manage/sso/redirect` 过渡页再 302 到 zeus authorize（带 PKCE `code_challenge_method=S256`、`scope=openid profile email`、`state`、`nonce`）；取消可回登录页。
3. **多副本与 state**：副本 A 发起 login，回调打到副本 B 成功；副本 A 创建的服务端会话副本 B 可校验、任一副本吊销全副本立即拒绝；**重复回调不能建立新会话**（保留原 Cookie 重放同一授权码 → IdP 拒绝换票 `exchange_failed`；服务端不要求 state 严格单次消费）；同浏览器并发登录各自独立 state Cookie 互不覆盖。
4. **回调落地**：成功后 302 到 SSO 回调过渡页（manage `/#/manage/sso/callback?redirect=…`，bianque `/console/#/sso/callback?sso_code=…&return_to=…`），URL 不含 token；过渡页显示「正在完成统一身份登录→登录成功」并进入原深链；失败落到同一回调页显示中文错误文案 + 重试/本地登录按钮。
5. **错误路径**：zeus 拒绝（`access_denied`）、state 过期、Provider 不可达、账号禁用、origin 不在白名单 → 对应错误码/400，前端出现可读文案，日志有细节。
6. **cookie 约束**：`AUTH_OIDC_ENABLED=true` + `AUTH_COOKIE_ENABLED=false` → `status.enabled=false` + 配置错误日志；本地登录正常；manage-frontend 以 `VITE_AUTH_MODE=cookie` 构建。
7. **身份**：身份主键为 `(iss, sub)`——不同 issuer 下相同 sub 不关联已有账号；首次登录建普通用户；不因 email 相同自动接管已有（尤其超管）账号；不因任何 claim 自动升超管；禁用用户被拒且不被 JIT 重建；bianque `auto_link` 开启也不绑定管理员/禁用账号且拒绝前不写库；并发建号冲突分支同样受 `auto_link`/管理员/禁用约束。
8. **登出**：本地登出清会话；「退出统一身份」经 `GET /api/v1/auth/oidc/logout` 清本地会话 → 302 zeus endsession（`post_logout_redirect_uri` 为无 fragment 中转端点）→ `/api/v1/auth/oidc/logout/callback` 校验 logout state → 302 `/#/manage/login`；zeus back-channel 后**仅对应 sid 的 OIDC 会话及其 JWT 失效**，其他设备 OIDC 会话与本地口令会话保留（无 sid 时按 `(iss, sub)` 降级仅吊销 OIDC 会话）；非法/重放 logout token 被拒/幂等无副作用。
9. **bianque**：登录弹框为 SSO 主入口 + 本地登录/注册兜底；点击经 `#/sso/redirect` 过渡页跳转；回调落 `/console/#/sso/callback?sso_code=…&return_to=…`（不再出现 `token=`），由回调页交换（`sso_code` 一次有效且绑定同浏览器 Cookie）后回 return_to；失败 `#/sso/callback?sso_error=<code>` 展示回调页错误态与重试/本地登录；旧 `?sso_code=`/`?sso_error=` query 兼容归一。
10. **回归**：`go test ./internal/app/auth/... ./internal/transport/http/parity/...`、manage-frontend vitest、bianque 相关测试全绿；组织仓 `python3 scripts/check-docs.py` 通过。

## 9. 待拍板事项

| # | 事项 | 建议 | 影响 |
|---|---|---|---|
| Q1 | state 存储选型：Redis（A）还是签名 Cookie（B） | **已定案并落地：B 加密 Cookie（AES-256-GCM）**。manage/bianque 均以共享密钥派生 AES-GCM 密钥，HttpOnly+SameSite=Lax+Secure(按 scheme)，Path=/api/v1/auth/oidc，TTL 10 分钟，按 state 派生 Cookie 名隔离并发登录；不选 Redis（manage Redis 可选、bianque Redis 未接入鉴权链路，避免新增部署依赖）。**正式 Session 与会话吊销索引另放数据库 `user_sessions` 共享表（多副本一致），与 state Cookie 解耦**；一次性语义 = 回调清 Cookie + IdP 授权码一次性（重复回调不建立新会话；不要求服务端 state 单次消费） | 已实现于两仓 |
| Q2 | 首次登录账号策略：默认 JIT 新用户（推荐）还是允许 email 自动绑定 | **已定案并落地：默认 JIT 建普通用户 + 禁止 email 自动绑定 + 不按 admin claim 提权 + 禁用账号拒绝 + 身份主键 `(iss, sub)`**。manage `AUTH_OIDC_LINK_BY_EMAIL` 缺省 false（显式开也仅限普通 active 且未绑定账号，超管/已绑他身份/禁用拒绝，条件更新）；bianque `auto_link` 缺省 false，统一绑定函数写入前校验 admin/disabled/auto_link 并条件更新（并发分支同路径）；**Zeus 环境彻底关闭自动绑定**；需要绑定走管理员显式绑定 | 已实现于两仓 |
| Q3 | bianque 是否纳入本轮（迁移/退役评估中） | **已定案并落地：bianque 仍在本轮运营范围**——P0/P1（加密 state、身份主键 `(iss, sub)`、一次性 `sso_code` 浏览器绑定、按 sid 吊销、服务端登出、SSO 页面）已对齐，并完成 P2 HttpOnly cookie 会话收敛（DB 会话表 + CSRF 双提交，与 manage 同构）；长期退役评估继续但不阻塞本轮上线 | 已实现于 bianque/bianque-web |
| Q4 | 统一入口：是否收敛为单一 HTTPS 域名 / 入口 | **已定案：生产统一收敛单一 HTTPS 域名/入口**（manage、bianque 各一个 HTTPS origin；`redirect_uris`/`post_logout_redirect_uri`/`backchannel_logout_uris` 按该 origin 登记）；内网多 IP 过渡入口保留 `PUBLIC_ORIGINS` 白名单兼容，生产不登记 | 已落实到 runbook 与 k3s43 验收拓扑 |
| Q5 | 是否需要 zeus 提供 groups / 角色 claim 以做组织同步 | **已定案：暂不需要**；权限与组织关系继续由 TuxBuddy/bianque 本地管理，不消费 `groups`/角色 claim 提权；bianque `team_sync` 保持关闭 | 依赖 zeus 扩展，后续如需再单独立项 |

## 10. 风险与外部依赖

| 风险 / 依赖 | 缓解 |
|---|---|
| zeus 对 `post_logout_redirect_uri` 仍按 `redirect_uris` 校验 | 过渡期把无 fragment 登出中转端点 `<origin>/api/v1/auth/oidc/logout/callback` 加入 `redirect_uris`；推动 zeus 侧独立 `post_logout_redirect_uris` 字段 |
| zeus `ValidRedirect` 拒绝带 `#` 的登出回跳地址 | 已新增无 fragment 中转端点 `/api/v1/auth/oidc/logout` + `/logout/callback`；`/#/manage/login` 仅作为本地 302 目标，不登记到 zeus |
| zeus back-channel logout token 形态（`typ=logout+jwt`、`aud`、`sid`、`jti`、无 `nonce`、`sub` 可缺）与 TuxBuddy 验签器兼容性 | manage 已按真实形态收紧校验并加单测（typ/aud/iat/exp/jti/nonce/events）；联调前用真实 token 样本复测；`sid` 精确吊销，`sub` 仅作降级 |
| `backchannel_logout_uris` 要求公网 HTTPS | zeus 配置校验接受公网 HTTPS URL；**投递时 zeus `netguard.Allow{}` 在拨号层拒绝解析到私网/回环的地址**（实测 `nip.io→10.60.226.44` 报 `backchannel logout POST failed`）。生产必须使用真实公网入口/DNS 或让 zeus 侧显式配置内网放行；k3s43 验收用 externalIP 公网 IP DNAT 临时验证，见 runbook §9 |
| 反向代理覆盖 `X-Forwarded-Proto` 导致 Secure Cookie / HTTPS scheme 判定错误 | 前端 nginx 必须透传外层 `X-Forwarded-Proto`（无该头才回退 `$scheme`）：manage 部署示例已改为 `map $http_x_forwarded_proto $upstream_proto`；bianque 部署 nginx 同样处理（runbook §2.2/§9） |
| bianque 存量库由较新上游版本迁移过（迁移编号 6/7 已被占用） | 本分支迁移已从 0006 调整为 **0008** `oidc_identity_issuer`，避开上游 6=`unify_created_by_to_creator` / 7=`requirement_source_identity_index`；存量库账本 6/7 作为已应用孤儿行保留、不触发 checksum 漂移，0008 正常执行，全新库同样兼容（已加 `TestRunMigrationsToleratesUpstreamLedger6And7` 回归） |
| 多入口 IP:port 与 zeus 精确白名单漂移 | 白名单清单与 zeus 登记同一份 runbook；启动日志打印生效 origin 列表（不含 secret） |
| 多副本密钥不一致（`AUTH_JWT_SECRET` / `auth.jwt_secret` 漂移）导致 state 解封失败 | cluster 模式启动校验强制共享密钥；密钥轮换后在途 state 作废重登；本地口令登录兜底 |
| hash 路由的 `#` 与回跳/登出冲突 | 登出已用无 fragment 中转；登录 `return_to` 只 302 到 `/#<path>`，前后端均有 `SanitizeReturnTo` 校验与单测 |
| storage 模式误开 OIDC | manage：`AUTH_COOKIE_ENABLED=false` 时 OIDC 自动禁用 + 告警，前端需 `VITE_AUTH_MODE=cookie` 构建；bianque 走一次性交换码（绑定浏览器）后长期收敛 cookie |
| email claim 未验证被用于账号接管 | 默认禁止 email 自动绑定；仅管理员显式绑定；bianque auto_link 绑定前排除管理员/禁用并条件更新 |
| 存量 OIDC 绑定（仅 `oidc_sub`）迁移到 `(iss, sub)` | manage `RepairData` 按 `AUTH_OIDC_ISSUER_URL` 回填（release 需带配置执行 `make migrate` 或在修复阶段运行；未配置 issuer 告警跳过）；重复 `sub` 保留最早一行、其余解绑并告警，管理员可重新显式绑定；bianque 启动时按 `auth.oidc.issuer` 回填。均为单 issuer 迁移口径 |
| state 重放错误码与文档旧口径不一致 | 重复回调由 IdP 授权码一次性拒绝 → `exchange_failed`（仍不能建立新会话）；验收口径已改为「重复回调不能建立新会话」，不引入服务端 state 消费存储 |
| 会话/登出账本 DB 故障 | `user_sessions` / `oidc_logout_jtis` 随 schema 迁移建表；会话 CREATE 失败返回错误、登录 fail-closed；`oidc_logout_jtis` 过期行清理 |
| 多副本 JWT 吊销依赖 Redis（内存为权威） | DB 会话吊销全副本即时；JWT 黑名单在未配 Redis 时仅本副本生效——生产多副本建议配置 Redis 或缩短 TTL（沿用 issue #32 口径） |
| bianque 退役评估未定导致投入浪费 | 先拍板 Q3；最小安全修复优先 |
