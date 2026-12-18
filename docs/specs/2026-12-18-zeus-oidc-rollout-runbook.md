# TuxBuddy 接入 zeus OIDC 上线 Runbook（登记 / 配置 / 迁移 / 验收）

- 日期：2026-12-18
- 关联设计：[2026-12-18-zeus-oidc-integration-design.md](2026-12-18-zeus-oidc-integration-design.md)
- 适用：manage-service / manage-frontend、bianque / bianque-web 以 zeus 为 OP 的 OIDC 上线
- 状态：Draft（配置样例、本地协议测试与本地真实 zeus 栈联调已通过；生产 zeus HTTPS 环境验收待执行）

## 0. 前置条件

1. **统一 HTTPS 入口**：浏览器访问入口与 `issuer` 同源；zeus 的 back-channel 通知地址必须是公网可达 HTTPS（`ValidRedirect` 校验会拒绝 HTTP/带 `#`/`\` 的地址）。纯内网 HTTP 过渡环境可暂不登记 `backchannel_logout_uris`，但登出只在本地生效，且需接受规格中的降级。
2. **secret 不落 git**：`client_secret` 用 `openssl rand -hex 32` 生成，只进部署 Secret / 配置中心；仓库里的 `CHANGE_ME_*` 只是占位。
3. **manage-frontend 构建模式**：`VITE_AUTH_MODE=cookie`（`.env.release` 默认已是 cookie；`VITE_AUTH_MODE=storage` 的构建无法恢复 OIDC Cookie 会话）。
4. **manage-service 会话模式**：`auth.cookie.enabled=true`；关闭时 OIDC 会自动停用（`status.enabled=false`）并打印配置告警。
5. **zeus 客户端 PKCE**：新接入统一使用 authorization code + PKCE S256；`sso.oidc.require_pkce` 开启时新客户端不得进入豁免清单。

## 1. zeus 侧登记（配置单）

### 1.1 客户端条目（`deploy/helm/zeus/config/sso.yaml` 的 `sso.clients`）

把下面两个客户端加入 `sso.clients`（域名替换为实际 HTTPS 入口；`client_secret` 的真实值由部署 Secret/注册表覆盖）：

```yaml
    - name: tuxbuddy-manage
      client_id: tuxbuddy-manage
      client_secret: CHANGE_ME_TUXBUDDY_MANAGE_SECRET
      redirect_uris:
        - https://manage.example.com/api/v1/auth/oidc/callback
        # zeus 当前用 redirect_uris 校验 post_logout_redirect_uri（无 fragment 中转端点）
        - https://manage.example.com/api/v1/auth/oidc/logout/callback
      backchannel_logout_uris:
        - https://manage.example.com/api/v1/auth/oidc/backchannel-logout

    - name: tuxbuddy-bianque
      client_id: tuxbuddy-bianque
      client_secret: CHANGE_ME_TUXBUDDY_BIANQUE_SECRET
      redirect_uris:
        - https://bianque.example.com/api/v1/auth/oidc/callback
      backchannel_logout_uris:
        - https://bianque.example.com/api/v1/auth/oidc/backchannel-logout
```

要点：

- `redirect_uris` 逐字精确匹配（协议/主机/端口/路径/查询串）；多入口（如内网多 IP:port）需逐条登记，且与 TuxBuddy 的 `PUBLIC_ORIGINS` 一一对应。生产建议收敛到单一 HTTPS origin。
- manage 的 `post_logout_redirect_uri` **不得**写 `https://manage.example.com/#/manage/login`（zeus `ValidRedirect` 拒绝 `#`）；中转端点 `/api/v1/auth/oidc/logout/callback` 已加入 `redirect_uris`，校验 logout state 后再本地 302 回 `/#/manage/login`。
- zeus `backchannel_logout_uris` 要求 HTTPS；TuxBuddy 两个应用的后端各暴露 `https://<origin>/api/v1/auth/oidc/backchannel-logout`。
- scope 统一 `openid profile email`；zeus 不发 `groups`/角色 claim，TuxBuddy 不做 claim 提权或团队自动同步。

### 1.2 onboard 声明（如 zeus 门禁要求）

按 zeus `onboard/registry/<name>.yaml` 约定声明 `sso_client`（门禁 `sso_clients_declared` 要求前端声明的 `sso_client` 必须 ⊆ chart `sso.clients`）：

```yaml
name: tuxbuddy-manage
kind: frontend
location: out-of-tree
deploy: { by: external }
sso_client: tuxbuddy-manage
```

（`tuxbuddy-bianque` 同理；以 zeus 运维当前的声明单命名/字段约定为准。）改完执行 zeus 仓 `make check-config check-helm check-onboard`，随后 `rollout restart deploy/sso`（配置为 ConfigMap subPath，挂载不热更）。

### 1.3 凭据注入（TuxBuddy 侧）

| 应用 | 环境变量 | 说明 |
| --- | --- | --- |
| manage-service | `AUTH_OIDC_CLIENT_SECRET` | Helm：`secrets.oidcClientSecret`（chart 生成 Secret）或 `existingSecret` 外部 Secret 的同名键；Compose：`docker/.env` |
| bianque | `BQ_AUTH_OIDC_CLIENT_SECRET` | 部署 Secret/env（不落 `etc/*.yaml`） |

## 2. TuxBuddy 侧配置

### 2.1 manage-service

配置优先级：env > YAML（`auth.oidc.*`）> 默认值。

```yaml
auth:
  cookie:
    enabled: true
    secure: auto
    same_site: lax
  oidc:
    enabled: true
    issuer_url: https://sso.example.com
    client_id: tuxbuddy-manage
    redirect_url: https://manage.example.com/api/v1/auth/oidc/callback
    # public_origins 只在 redirect_url 留空时参与推导白名单，如：
    # public_origins: ["https://manage.example.com"]
    scopes: ["openid", "profile", "email"]
    email_claim: email
    link_by_email: false
    login_redirect: /manage/dashboard
    post_logout_redirect: https://manage.example.com/api/v1/auth/oidc/logout/callback
```

- Compose：`manage/configs/manage-service.yaml` 已有 `auth.cookie / auth.oidc` 段；也可在 `manage/docker/.env` 用 `AUTH_OIDC_*` 覆盖（模板见 `manage/docker/.env.example`）。
- Helm：改 `manage/configs/manage-service.yaml` → `manage/scripts/sync-k8s-configs.sh` → 填 `secrets.oidcClientSecret`（或 `existingSecret`）→ `helm upgrade` → `rollout restart deploy/manage-service`。
- 关键约束：`redirect_url` 或（留空时）请求 origin 必须在 `public_origins` 白名单内，否则 `/api/v1/auth/oidc/login` 返回 400 并记 `redirect_origin_not_allowed`；`link_by_email` 保持 `false`（zeus 不声明 email 已验证）。

### 2.2 bianque

```yaml
auth:
  oidc:
    issuer: https://sso.example.com
    client_id: tuxbuddy-bianque
    redirect_url: https://bianque.example.com/api/v1/auth/oidc/callback
    public_origins: ["https://bianque.example.com"]
    console_redirect: /console/
    auto_link: false
```

对应 env：`BQ_AUTH_OIDC_ISSUER` / `BQ_AUTH_OIDC_CLIENT_ID` / `BQ_AUTH_OIDC_CLIENT_SECRET` / `BQ_AUTH_OIDC_REDIRECT_URL` / `BQ_AUTH_OIDC_PUBLIC_ORIGINS`。`auto_link` 在 zeus 环境保持关闭；`team_sync` 无 `groups` claim 不可用，保持关闭。回调 URL 只携带一次性 `sso_code`，由前端 `POST /api/v1/auth/oidc/exchange`（同源自动携带绑定 Cookie `bianque_oidc_exchange`，TTL 60s、一次核销）换取 JWT。

## 3. 存量数据迁移

升级前先备份数据库；迁移均为幂等可重入。

- **manage-service**：
  - 新表 `user_sessions`、`oidc_logout_jtis`；`users` 新增可空 `oidc_issuer` 与联合唯一索引 `uk_user_oidc_identity(oidc_issuer, oidc_sub)`。
  - `RepairData.backfillUserOIDCIssuer`：旧空间 `oidc_sub=''` 归一 NULL；重复 `oidc_sub` 保留最早一行、其余解除绑定（日志 `duplicate legacy oidc_sub bindings cleared`，管理员可后台重新显式绑定）；按 `AUTH_OIDC_ISSUER_URL` 回填 `oidc_issuer`。
  - **迁移时必须带 `AUTH_OIDC_ISSUER_URL`**（release 模式 `MIGRATION_MODE=skip` 时需运维执行 `make migrate`，env 同样带上）；未配置会告警跳过，启用 OIDC 后这些旧绑定不会命中（需重新绑定）。核对：
    ```sql
    SELECT COUNT(*) FROM users WHERE oidc_sub IS NOT NULL AND oidc_issuer IS NULL; -- 期望 0
    ```
- **bianque**：
  - 新表 `bq_oidc_session`、`bq_oidc_exchange_code`、`bq_oidc_logout_jti`、`bq_revoked_token_jti`；编号迁移 0006 删除旧单列唯一索引 `idx_bq_user_oidc_sub`，新建联合唯一索引 `uk_bq_user_oidc_identity(oidc_issuer, oidc_sub)`。
  - 启动时 `repo.BackfillOidcIssuer` 按 `auth.oidc.issuer` 原子回填空 `oidc_issuer` 行（幂等，已有 issuer 不改写）。核对：
    ```sql
    SELECT COUNT(*) FROM bq_user WHERE oidc_sub IS NOT NULL AND oidc_issuer IS NULL; -- 期望 0
    ```
  - 存量 session 为前端 localStorage JWT：升级后旧 JWT 无 `jti/sid`，仍按原 TTL/role/epoch 校验；重新登录后签发带 `jti/iss/sid` 的新令牌。旧 `?token=` 回调入口已移除，未完成的旧登录重新发起即可。

## 4. 发布顺序

1. zeus：加客户端条目 → `make check-config check-helm check-onboard` → `rollout restart deploy/sso`。
2. manage-service / bianque 先发布**兼容后端**（新表/迁移/新端点，OIDC 开关暂不打开；`cookie.enabled=true` 对现有 storage 客户端无破坏）。
   - 带 `AUTH_OIDC_ISSUER_URL` / `auth.oidc.issuer` 执行迁移并核对 §3 查询。
3. manage-frontend 以 `VITE_AUTH_MODE=cookie` 构建发布（release 构建默认）；确认本地账号登录/登出、`/api/v1/auth/me` 正常。
4. 打开 `AUTH_OIDC_ENABLED=true` / bianque 四要素配置，注入对应 `client_secret` seat，滚动重启。
5. 按 §5 验收；不通过时按 §6 回滚 OIDC 开关。

## 5. 验收清单

### 5.1 基础与错误路径

- `GET /api/v1/auth/oidc/status` 对应 `enabled=true`（manage 另需 `AUTH_COOKIE_ENABLED=true`）。
- manage `/#/manage/login` 出现「统一身份登录（SSO）」；点击跳转 zeus authorize，含 `code_challenge_method=S256`、`scope=openid profile email`、`state`、`nonce`。
- 点击 SSO 先进入 `/#/manage/sso/redirect?redirect=…` 发起过渡页（250ms 后跳 zeus；取消可回登录页）；成功回调 302 到 `/#/manage/sso/callback?redirect=…`（URL 不含 token），回调页显示「正在完成统一身份登录→登录成功」并经 `/api/v1/auth/me` 恢复用户后进入深链（如 `/manage/instances/1?tab=overview`）。
- 失败回调 302 到 `/#/manage/sso/callback?sso_error=<白名单 code>`（bianque 为 `/console/#/sso/callback?sso_error=…`；state 已验真时附带 `redirect`/`return_to`，重试保留原深链）；回调页显示中文文案 + 错误码 +「重新使用统一身份登录」/「使用本地账号登录」；服务端日志有细节（不含 secret/code/token）。白名单：`state_invalid/idp_error/exchange_failed/id_token_invalid/provider_unavailable/account_disabled/account_link_denied/internal_error`。
- 重复 `state`/`code` 参数、重复回调（保留原 Cookie 重放）不能建立新会话。
- `AUTH_COOKIE_ENABLED=false` 时 manage `status.enabled=false` 且日志有配置告警；`redirect_url`/origin 不在白名单 → `/login` 400 且日志 `redirect_origin_not_allowed`。

### 5.2 多副本与并发

- 副本 A 发起 login，回调落到副本 B 成功；任一副本创建的服务端会话其他副本可校验；任一副本吊销（登出/禁用）全副本下一次请求 401。
- 同浏览器两标签页同时登录各自独立 state Cookie，旧标签页回调不覆盖新登录 state；后完成者建立当前会话。

### 5.3 身份与绑定

- 首次登录 JIT 建普通用户（非超管）；同邮箱已有本地账号不被自动接管（`link_by_email`/`auto_link` 默认关闭）；任何 claim 不提权。
- 同一 `sub` 在不同 issuer 下互不关联（身份主键 `(iss, sub)`）。
- 禁用账号登录返回 `account_disabled`；bianque `auto_link=true` 时管理员/禁用账号拒绝且拒绝前不写入绑定。

### 5.4 登出与 back-channel

- manage 本地登出：`POST /api/v1/auth/logout` 后旧 Cookie 立即 401。
- manage「退出统一身份」：`GET /api/v1/auth/oidc/logout` 先清本地会话并 302 zeus endsession（`post_logout_redirect_uri` 为无 fragment 的 `/api/v1/auth/oidc/logout/callback`，带 `state`）；zeus 回跳后校验 logout state → 302 `/#/manage/login`。
- zeus 侧登出通知 back-channel：
  - 仅对应 `sid` 的 OIDC 会话及其 JWT 失效；同用户其他设备 OIDC 会话与本地口令会话仍有效（直到各自 TTL/登出）。
  - 缺 `sid` 的 logout token 按 `(iss, sub)` 降级仅吊销该用户 OIDC 会话；非法 token（错 `typ`/`aud`/`iss`/过期/含 `nonce`/缺 `jti`/缺 `events`）返回 401 且无副作用；同 `jti` 重放幂等。
  - 注：未配置 Redis 时 JWT 黑名单内存态只在处理通知的副本生效，多副本生产建议配 Redis（管理面 DB 会话吊销已跨副本生效）。
- bianque `POST /api/v1/auth/logout` 后原 JWT 立即 401；back-channel 后该 `sid` 会话失效、其他设备/本地口令 token 保留。

### 5.5 bianque 专项

- 回调 URL 为 `/console/#/sso/callback?sso_code=<一次性码>&return_to=<encoded>`（不再有 `token=` / 错误原文）；回调页调用 `/api/v1/auth/oidc/exchange`（`sso_code` 60s 过期、一次核销、必须同浏览器携带 `bianque_oidc_exchange` Cookie 才能兑换）；成功后「登录成功」过渡并回 return_to（仅允许 `/console` 同源路径）。
- `sso_error` 只含白名单 code，回调页显示中文文案 + 重试/本地登录；旧 `?sso_code=`/`?sso_error=` query 归一为 `#/sso/callback`；本地登录/注册仍可用。

### 5.6 回归与门禁

- manage-service：`go test ./...`（含 auth/parity/routeinv/openapi/db）。
- bianque：`go test ./...`、`make ts-gen` 后 TS 契约门禁通过；`bianque/web` 的 `pnpm test` / `pnpm build`。
- manage-frontend：`npm run test`、`npm run typecheck`、`npm run build`（确认构建模式为 cookie）。
- 组织仓：`python3 scripts/check-docs.py` 通过。

## 6. 回滚

1. **关闭 OIDC 入口**：manage 设 `AUTH_OIDC_ENABLED=false`（或撤销 env/ConfigMap 覆盖并 `rollout restart`）；bianque 清空 `auth.oidc.{issuer,client_id,client_secret}` 或移除 env 后重启（四要素缺一即整关闭、status=false、登录面回本地口令）。
2. **前端**：如需回到旧行为，用 `VITE_AUTH_MODE=storage` 重新构建部署（cookie 会话与 local token 由后端同时签发，向后兼容）。
3. **zeus**：DB `sso_client` 设 `enabled=false`（立即吊销）或从 chart 客户端表移除后重启 sso。
4. **数据**：迁移只增表/列/索引（bianque 0006 删旧单列索引为不可逆），回滚程序版本不回滚 schema；新表无数据依赖，可保留。
5. **备注**：回滚到不识别 DB 会话的旧版 manage-service 后，现有 Cookie 会话全部失效，用户需重新登录；这是预期行为。

## 7. 已知限制与后续

- `post_logout_redirect_uri` 仍受 zeus `redirect_uris` 校验限制（过渡期把登出中转端点加入 `redirect_uris`）；zeus 提供独立字段后迁移。
- bianque 目前只有本地服务端登出，未实现 zeus RP-Initiated Logout 中转（「退出统一身份」对 bianque 为可选后续项）；长期收敛到 HttpOnly cookie 会话属 P2。
- 未配置 Redis 的多副本部署，JWT 单令牌吊销/`sid` 会话吊销依赖各副本 DB 查询（`jti`/`sid` hook 已走 DB），但 `revokeAllForUser` 类 jti 黑名单仍沿用内存+Redis 写穿语义（见设计文档 §10）。
- 本地真实 zeus 栈联调已通过（见 §8）；生产 zeus HTTPS 环境、公网 back-channel 投递与浏览器页面 E2E 仍需按 §5 联调并记录证据。

## 8. 本地真实 zeus 栈联调记录（2026-12-18）

环境：本机 Docker 拉起 zeus 四服务（iam/user/passport/sso + MySQL/Redis/网关），HTTP 回环 issuer；manage-service 与 bianque 使用临时 SQLite 配置连接该 issuer，客户端通过 zeus `sso.clients` 声明式登记。为绕开本机测试环境的 Kitex 域名解析问题，测试栈内 RPC 使用静态容器 IP（仅测试编排差异，非产品代码）。

已验证：

- zeus 平台登录 + `POST /api/v1/sso/session` 建立统一会话。
- **manage**：`/api/v1/auth/oidc/login` 302 zeus authorize（`code_challenge_method=S256`、`state`、`nonce`、登记的回调 `redirect_uri`）→ 回调换票/验签/JIT 建户（`oidc-1`）→ 302 `/#/manage/sso/callback?redirect=/manage/instances/1?tab=overview` → `/api/v1/auth/me` 恢复 Cookie 会话。
- **manage 重放**：保留原 state Cookie 重放同一回调 → 302 `sso_error=exchange_failed` 且保留 `redirect`，不产生新会话（`/auth/me` 401）。
- **manage 登出**：`/api/v1/auth/oidc/logout` → zeus endsession（`client_id` + 无 fragment `post_logout_redirect_uri` + `state`）→ `/api/v1/auth/oidc/logout/callback` → 302 `/#/manage/login`；本地会话失效（`/auth/me` 401）。
- **bianque**：登录发起 → callback 302 `/console/#/sso/callback?sso_code=…&return_to=…` 且下发绑定 Cookie → `POST /api/v1/auth/oidc/exchange` 一次核销换 JWT → `/api/v1/auth/me` 成功；同一 `sso_code` 重放兑换被拒；`POST /api/v1/auth/logout` 后原 JWT 失效（401）。
- 身份冲突路径：本地已存在同名 `admin` 且 `auto_link=false` 时 bianque 回调落 `sso_error=account_link_denied`（不自动绑定）；测试中改用不同本地管理员名后 JIT 成功。

未覆盖（需生产/预发验收）：

- back-channel logout 真实投递（zeus 要求 `backchannel_logout_uris` 为公网 HTTPS，回环 HTTP 无法登记，仍由 mock IdP 协议测试覆盖）；
- 浏览器端页面流转/视觉与多副本部署（前端单测/构建已绿，多副本会话由单测覆盖）；
- 生产域名 HTTPS 证书、Ingress 头与真实网络拓扑。
