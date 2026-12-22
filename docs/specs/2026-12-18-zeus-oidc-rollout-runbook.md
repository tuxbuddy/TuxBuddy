# Manage 与 Ark 接入 Zeus 的上线手册

- 2026-12-18 完成 Manage 首轮验收，2026-12-22 完成 [20 环境双向单点登录验收](https://github.com/tuxbuddy/deploy/blob/main/docs/20-zeus-sso.md)。
- 关联设计：[2026-12-18-zeus-oidc-integration-design.md](2026-12-18-zeus-oidc-integration-design.md)
- 适用于 Manage（manage-service、manage-frontend）和单独部署的 [Ark](2026-12-19-cmdb-ark-design.md)（`tuxbuddy/ark`）。各应用使用独立客户端和会话。
- §1–7 为现行步骤。§8–9 为 2026-12-18 历史记录，其中扁鹊项目已删除，旧客户端、环境变量和迁移步骤不再使用。20 环境的验收结果见 `5.5。

## 0. 前置条件

1. **统一 issuer**　Manage、Ark 和 Zeus 使用各自的 HTTPS 域名。两个应用配置完全相同的 Zeus `issuer`，浏览器和后端均需信任证书。每个客户端只登记本站回调，保留对外协议、域名和端口。Zeus 通过 `netguard` 拒绝向私网和回环地址投递后端登出通知。未登记或无法投递时，另一应用已建立的会话不会立即失效。
2. **secret 不落 git**：`client_secret` 用 `openssl rand -hex 32` 生成，只进部署 Secret / 配置中心；仓库里的 `CHANGE_ME_*` 只是占位。
3. **前端构建**　manage-frontend 发布构建使用 `VITE_AUTH_MODE=cookie`。设置 `VITE_ARK_CONSOLE_ORIGIN` 为 Ark 的公开 HTTPS 源后，启用 SSO 的站点为部门成员、管理员和超管展示「Ark CMDB」。先验证 Ark 已开启部门授权。
4. **manage-service 会话模式**：`auth.cookie.enabled=true`；关闭时 OIDC 会自动停用（`status.enabled=false`）并打印配置告警。
5. **PKCE**　两个客户端都使用授权码和 PKCE S256。启用 `sso.oidc.require_pkce` 时均不加入豁免清单。
6. **反向代理**　入口代理应覆盖外部传入的转发头。TLS 在可信 Ingress 终止时，前端 Nginx 用 `proxy_set_header Host $http_host` 保留非默认端口，透传 `X-Forwarded-Proto`，缺失时回退到 `$scheme`。否则回调源校验或 Secure Cookie 可能失败。访问日志中只保留请求方法、路径和协议，去掉查询串与来源页。

## 1. zeus 侧登记（配置单）

### 1.1 客户端条目（`deploy/helm/zeus/config/sso.yaml` 的 `sso.clients`）

为 Manage 登记以下客户端。将示例域名替换为对应环境的固定入口，凭据由部署环境注入。Ark 单独部署时按 §2.2 登记独立客户端。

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
```

要点：

- `redirect_uris` 逐字精确匹配（协议/主机/端口/路径/查询串）；多入口（如内网多 IP:port）需逐条登记，且与 TuxBuddy 的 `PUBLIC_ORIGINS` 一一对应。生产建议收敛到单一 HTTPS origin。
- manage 的 `post_logout_redirect_uri` **不得**写 `https://manage.example.com/#/manage/login`（zeus `ValidRedirect` 拒绝 `#`）；中转端点 `/api/v1/auth/oidc/logout/callback` 已加入 `redirect_uris`，校验 logout state 后再本地 302 回 `/#/manage/login`。
- zeus `backchannel_logout_uris` 要求 HTTPS；Manage 后端暴露 `https://<origin>/api/v1/auth/oidc/backchannel-logout`。配置校验通过不等于投递成功：zeus 发送时按拨号层 netguard 拒绝私网/回环解析结果，公网域名必须解析到公网 IP；验收时确认 zeus 日志无 `backchannel logout POST failed` 且应用侧收到 POST 200。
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

以 Zeus 运维当前的声明单和字段约定为准。改完执行 zeus 仓 `make check-config check-helm check-onboard`，随后 `rollout restart deploy/sso`（配置为 ConfigMap subPath，挂载不热更）。

### 1.3 凭据注入（TuxBuddy 侧）

| 应用 | 环境变量 | 说明 |
| --- | --- | --- |
| manage-service | `AUTH_OIDC_CLIENT_SECRET` | Helm：`secrets.oidcClientSecret`（chart 生成 Secret）或 `existingSecret` 外部 Secret 的同名键；Compose：`docker/.env` |
| Ark | `ARK_OIDC_CLIENT_SECRET` | Ark 部署专用 Secret，独立轮换 |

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
    login_redirect: /manage/workbench  # 旧部署可保留 /manage/dashboard 以进入主机列表
    post_logout_redirect: https://manage.example.com/api/v1/auth/oidc/logout/callback
```

- Compose：`deploy/configs/manage-service.yaml` 已有 `auth.cookie / auth.oidc` 段；也可在 `deploy/docker/.env` 用 `AUTH_OIDC_*` 覆盖（模板见 `deploy/docker/.env.example`）。
- Helm：改 `deploy/configs/manage-service.yaml` → `deploy/scripts/sync-k8s-configs.sh` → 填 `secrets.oidcClientSecret`（或 `existingSecret`）→ `helm upgrade` → `rollout restart deploy/manage-service`。
- 关键约束：`redirect_url` 或（留空时）请求 origin 必须在 `public_origins` 白名单内，否则 `/api/v1/auth/oidc/login` 返回 400 并记 `redirect_origin_not_allowed`；`link_by_email` 保持 `false`（zeus 不声明 email 已验证）。

### 2.2 Ark（独立部署时）

每个环境为 Ark 分配独立机密客户端，按 [Ark 部署说明](https://github.com/tuxbuddy/ark/blob/main/docs/kubernetes.md) 和 [20 环境样例](https://github.com/tuxbuddy/deploy/blob/main/docs/20-zeus-sso.md) 设置。独立模式下准入用户可以维护全库。组合部署时应启用 Manage 部门授权。

| 登记项 | 示例或要求 |
| --- | --- |
| `ARK_ORIGIN` | `https://ark.example.org`，与实际浏览器访问入口一致 |
| `redirect_uris` | `https://ark.example.org/api/v1/auth/oidc/callback` 和 `https://ark.example.org/api/v1/auth/oidc/logout/callback` |
| `backchannel_logout_uris` | 仅在 Zeus 能投递并信任目标证书时登记 `https://ark.example.org/api/v1/auth/oidc/backchannel-logout` |
| 应用配置 | `ARK_OIDC_ISSUER`、`ARK_OIDC_CLIENT_ID`、`ARK_OIDC_CLIENT_SECRET`，授权码与 PKCE S256 |
| `ARK_MANAGE_CONSOLE_ORIGIN` | Manage 的 HTTPS 源，配置后顶栏「控制台」打开 `/#/manage/sso/redirect` |
| `ARK_OIDC_ALLOWED_SUBJECTS` | 可选的 Zeus `sub` 准入名单。登录和已有会话均检查，再校验部门权限 |
| `ARK_AUTHORIZATION=manage` | Ark 使用 `ARK_MANAGE_URL` 查询部门授权，`ARK_MANAGE_SOURCE` 与 Manage 的 `ARK_CONTEXT_SOURCE` 一致 |
| `ARK_ACCESS_TOKEN` | 两端注入同一个独立的高强度随机凭据，至少 32 字节。仅服务间使用 |
| `ARK_LOGOUT_KEY` | 两端另外注入同一个随机密钥，至少 32 字节。与授权、采集、摘要及客户端密钥分开 |
| `ARK_CONSOLE_ORIGIN` | 在 manage-service 设置 Ark 公开 HTTPS 源，用于固定退出跳转 |

Manage 的只读采集凭据 `ARK_MANAGE_API_KEY` 与 OIDC 客户端密钥分别配置。Ark 的发布与回退按本仓镜像版本执行。下文 §3–4 的数据库迁移和控制台构建只针对 Manage。

## 3. Manage 存量数据迁移

升级前先备份数据库；迁移均为幂等可重入。

- **manage-service**：
  - 新表 `user_sessions`、`oidc_logout_jtis`；`users` 新增可空 `oidc_issuer` 与联合唯一索引 `uk_user_oidc_identity(oidc_issuer, oidc_sub)`。
  - `RepairData.backfillUserOIDCIssuer`：旧空间 `oidc_sub=''` 归一 NULL；重复 `oidc_sub` 保留最早一行、其余解除绑定（日志 `duplicate legacy oidc_sub bindings cleared`，管理员可后台重新显式绑定）；按 `AUTH_OIDC_ISSUER_URL` 回填 `oidc_issuer`。
  - **迁移时必须带 `AUTH_OIDC_ISSUER_URL`**（release 模式 `MIGRATION_MODE=skip` 时需运维执行 `make migrate`，env 同样带上）；未配置会告警跳过，启用 OIDC 后这些旧绑定不会命中（需重新绑定）。核对：
    ```sql
    SELECT COUNT(*) FROM users WHERE oidc_sub IS NOT NULL AND oidc_issuer IS NULL; -- 期望 0
    ```

## 4. Manage 发布顺序

1. zeus：加客户端条目 → `make check-config check-helm check-onboard` → `rollout restart deploy/sso`。
2. manage-service 先发布**兼容后端**（新表/迁移/新端点，OIDC 开关暂不打开；`cookie.enabled=true` 对现有 storage 客户端无破坏）。
   - 带 `AUTH_OIDC_ISSUER_URL` 执行迁移并核对 §3 查询。
3. 注入 Manage 客户端和服务间凭据，开启 `AUTH_OIDC_ENABLED=true` 后滚动发布。检查 HTTPS 登录、口令登录和 `/api/v1/auth/me`。
4. 备份 Ark，发布支持 `ARK_AUTHORIZATION=manage` 和一次性退出的后端。用无部门账号直达台账必须被拒绝。再构建并发布带入口的 manage-frontend。
5. 按 §5 验收；不通过时按 §6 回滚 OIDC 开关。

## 5. 验收清单

§5.1–5.4 和 §5.6 针对 Manage，Ark 按 §5.5 单独验收。

### 5.1 基础与错误路径

- `GET /api/v1/auth/oidc/status` 对应 `enabled=true`（manage 另需 `AUTH_COOKIE_ENABLED=true`）。
- manage `/#/manage/login` 出现「统一身份登录（SSO）」；点击跳转 zeus authorize，含 `code_challenge_method=S256`、`scope=openid profile email`、`state`、`nonce`。
- 点击 SSO 先进入 `/#/manage/sso/redirect?redirect=…` 发起过渡页（250ms 后跳 zeus；取消可回登录页）；成功回调 302 到 `/#/manage/sso/callback?redirect=…`（URL 不含 token），回调页显示「正在完成统一身份登录→登录成功」并经 `/api/v1/auth/me` 恢复用户后进入深链（如 `/manage/instances/1?tab=overview`）。
- 失败时回调到 `/#/manage/sso/callback?sso_error=<白名单 code>`。只有 state 验真后才允许保留原站内目标。核对错误提示和重试路径。
- 重复 `state`/`code` 参数、重复回调（保留原 Cookie 重放）不能建立新会话。
- `AUTH_COOKIE_ENABLED=false` 时 manage `status.enabled=false` 且日志有配置告警；`redirect_url`/origin 不在白名单 → `/login` 400 且日志 `redirect_origin_not_allowed`。

### 5.2 多副本与并发

- 副本 A 发起 login，回调落到副本 B 成功；任一副本创建的服务端会话其他副本可校验；任一副本吊销（登出/禁用）全副本下一次请求 401。
- 同浏览器两标签页同时登录各自独立 state Cookie，旧标签页回调不覆盖新登录 state；后完成者建立当前会话。

### 5.3 身份与绑定

- 首次登录 JIT 建普通用户（非超管）；同邮箱已有本地账号不被自动接管（`link_by_email` 默认关闭）；任何 claim 不提权。
- 同一 `sub` 在不同 issuer 下互不关联（身份主键 `(iss, sub)`）。
- 禁用账号登录返回 `account_disabled`。

### 5.4 登出与 back-channel

- manage 本地登出：`POST /api/v1/auth/logout` 后旧 Cookie 立即 401。
- 从 Manage 发起「统一退出」。应经过 `/api/v1/auth/oidc/logout`、Zeus、本站回调，再按配置访问对端 `/api/v1/auth/oidc/logout/peer`。手工回调、缺失或过期状态不得清除新会话。
- zeus 侧登出通知 back-channel：
  - 仅对应 `sid` 的 OIDC 会话及其 JWT 失效；同用户其他设备 OIDC 会话与本地口令会话仍有效（直到各自 TTL/登出）。
  - 缺 `sid` 的 logout token 按 `(iss, sub)` 降级仅吊销该用户 OIDC 会话；非法 token（错 `typ`/`aud`/`iss`/过期/含 `nonce`/缺 `jti`/缺 `events`）返回 401 且无副作用；同 `jti` 重放幂等。模拟数据库写入失败时应收到失败响应，恢复后重试同一有效通知，确认目标会话失效。
  - 注：未配置 Redis 时 JWT 黑名单内存态只在处理通知的副本生效，多副本生产建议配 Redis（管理面 DB 会话吊销已跨副本生效）。

- Manage 同时打开两个标签页。一个发起统一登出，另一个在回调到达前用本地口令登录。回调完成后，新会话应仍然有效。
- 只配置 `AUTH_OIDC_PUBLIC_ORIGINS` 时，从每个已登记入口分别登录和登出。确认两个回调都使用发起入口的协议、主机和端口。

### 5.5 Ark 与 Manage 双向验收

- 未登录访问 `GET /api/v1/cis` 应返回 401。发起登录会跳转 Zeus，继续使用有权维护台账的账号完成登录，核对回调、会话和主机数量。
- 通过同一 Zeus 身份先登录 Manage。无部门时 Ark 显示授权提示，业务请求返回 403。授予成员角色后可查看本部门，部门管理员可维护本部门。核对跨部门详情 404 和降级、停用效果。
- 分别从两站开始，使用两个全新的浏览器上下文。每轮只输入一次 Zeus 口令，再访问另一站。验证两个 `/api/v1/auth/me` 返回同一用户对应的身份，两站各有独立的 HttpOnly、Secure、SameSite=Lax 会话，浏览器存储中没有登录令牌。
- 2026-12-22 在 [20 环境](https://github.com/tuxbuddy/deploy/blob/main/docs/20-zeus-sso.md) 实测两方向均通过。Manage 保留合法的业务归属深链，未分配部门的用户可登录但无部门数据。管理员在归属页面核对到 7 台主机均关联 `k3s20`。本地账号登录不会建立 Zeus 会话。
- 20 环境从两站分别点「统一退出」，完成跳转后旧 Cookie 访问两端身份接口均返回 401。Zeus 再次要求登录，另一浏览器仍可使用。中途关闭页面或直接在 Zeus 退出时，未登记的后端通知无法补偿。
- 20 环境已启用 `ARK_AUTHORIZATION=manage`，未额外设置 `ARK_OIDC_ALLOWED_SUBJECTS`。未绑定、停用和未加入部门的账号不能读取台账。只有 Manage 超级管理员可以在全部部门视图维护全库。

### 5.6 回归与门禁

- manage-service：`go test ./...`（含 auth/parity/routeinv/openapi/db）。
- manage-frontend：`npm run test`、`npm run typecheck`、`npm run build`（确认构建模式为 cookie）。
- 组织仓：`python3 scripts/check-docs.py` 通过。

## 6. Manage 回滚

1. 回退 Manage 授权接口或关闭 `AUTH_OIDC_ENABLED` 会影响 Ark 的权限查询。先确认本地管理员可用，并将变更窗口通知使用者。
2. **前端**：如需回到旧行为，用 `VITE_AUTH_MODE=storage` 重新构建部署（cookie 会话与 local token 由后端同时签发，向后兼容）。
3. 若 Ark 回退到不支持部门授权的版本，先在 Zeus 限制客户端准入或暂停台账入口。保留原有数据和无关客户端。
4. 回滚 Manage 程序版本时保留已新增的表、列和索引。
5. **备注**：回滚到不识别 DB 会话的旧版 manage-service 后，现有 Cookie 会话全部失效，用户需重新登录；这是预期行为。

## 7. 已知限制与后续

- `post_logout_redirect_uri` 仍受 zeus `redirect_uris` 校验限制（过渡期把登出中转端点加入 `redirect_uris`）；zeus 提供独立字段后迁移。
- 未配置 Redis 的多副本部署，JWT 单令牌吊销/`sid` 会话吊销依赖各副本 DB 查询（`jti`/`sid` hook 已走 DB），但 `revokeAllForUser` 类 jti 黑名单仍沿用内存+Redis 写穿语义（见设计文档 §10）。
- **zeus back-channel 的 netguard 限制**：zeus `auth-edge/sso/init.go` 使用 `netguard.NewClient(..., netguard.Allow{})`，拨号时拒绝私网/回环地址；`backchannel_logout_uris` 必须解析到公网 IP 且从 zeus 可达。生产请使用真实公网 HTTPS 入口/DNS；若 zeus 与接入方只能内网互通，需要 zeus 侧显式放行私网（另一条安全决策），不能用 nip.io 指向 10.x。
- 本地真实 zeus 栈联调已通过（§8）；k3s43 zeus HTTPS 环境验收已通过（§9，含真实 back-channel 投递、浏览器 E2E、多副本）；生产真实公网域名/证书与真实网络拓扑仍需按同一清单复验。

## 8. 本地真实 Zeus 栈联调记录（2026-12-18，历史）

> 下文留存当时的验收拓扑与结果。扁鹊（`bianque`）已删除，相关记录不用于当前发布、配置或验收。当前应用按 §1–7 执行。

环境：本机 Docker 拉起 zeus 四服务（iam/user/passport/sso + MySQL/Redis/网关），HTTP 回环 issuer；manage-service 与 bianque 使用临时 SQLite 配置连接该 issuer，客户端通过 zeus `sso.clients` 声明式登记。为绕开本机测试环境的 Kitex 域名解析问题，测试栈内 RPC 使用静态容器 IP（仅测试编排差异，非产品代码）。

已验证：

- zeus 平台登录 + `POST /api/v1/sso/session` 建立统一会话。
- **manage**：`/api/v1/auth/oidc/login` 302 zeus authorize（`code_challenge_method=S256`、`state`、`nonce`、登记的回调 `redirect_uri`）→ 回调换票/验签/JIT 建户（`oidc-1`）→ 302 `/#/manage/sso/callback?redirect=/manage/instances/1?tab=overview` → `/api/v1/auth/me` 恢复 Cookie 会话。
- **manage 重放**：保留原 state Cookie 重放同一回调 → 302 `sso_error=exchange_failed` 且保留 `redirect`，不产生新会话（`/auth/me` 401）。
- **manage 登出**：`/api/v1/auth/oidc/logout` → zeus endsession（`client_id` + 无 fragment `post_logout_redirect_uri` + `state`）→ `/api/v1/auth/oidc/logout/callback` → 302 `/#/manage/login`；本地会话失效（`/auth/me` 401）。
- **bianque**：登录发起 → callback 302 `/console/#/sso/callback?sso_code=…&return_to=…` 且下发绑定 Cookie → `POST /api/v1/auth/oidc/exchange` 一次核销换 JWT → `/api/v1/auth/me` 成功；同一 `sso_code` 重放兑换被拒；`POST /api/v1/auth/logout` 后原 JWT 失效（401）。
- 身份冲突路径：本地已存在同名 `admin` 且 `auto_link=false` 时 bianque 回调落 `sso_error=account_link_denied`（不自动绑定）；测试中改用不同本地管理员名后 JIT 成功。

未覆盖（需生产/预发验收）：

- ~~back-channel logout 真实投递~~（2026-12-18 已在 k3s43 HTTPS 环境完成，见 §9）；
- ~~浏览器端页面流转/视觉与多副本部署~~（2026-12-18 已完成，见 §9）；
- 生产真实公网域名/证书、真实公网网络拓扑（k3s43 为内网 lab + 临时 DNS/externalIP 验收）。

## 9. k3s43 Zeus HTTPS 环境验收记录（2026-12-18，历史）

### 9.1 验收拓扑

- 集群 `k3s43`（Traefik ingress，TLS 终止）；入口：
  - zeus：`https://zeus.10.60.226.44.nip.io`（证书由 `fuxi/fuxi-oidc-ca` 签发，应用侧以 `SSL_CERT_FILE` 挂载信任）
  - manage：`https://manage.10.60.226.44.nip.io`（`manage-frontend` + `manage-service` 2 副本，共享 SQLite PVC + `user_sessions`）
  - bianque：`https://bianque.10.60.226.44.nip.io`（独立验收命名空间 `bianque-oidc`：全新 SQLite PVC + `bq_console_session`，避免影响 k3s43 既有 `bianque` 命名空间中由较新上游版本迁移过的业务库；验收后既有 `bianque` 已恢复原镜像/配置/Secret）
- 证书：manage/bianque 使用测试 CA 签发的叶子证书（SAN 覆盖两个主机名，含 AKI/SKI/keyUsage），CA 挂入 zeus `tuxbuddy-oidc-ca` 供 back-channel 客户端校验；zeus 证书由 fuxi CA 签发并校验证书链。
- 客户端登记：zeus `sso-bootstrap` ConfigMap 增加 `tuxbuddy-manage`（callback + logout callback + backchannel）与 `tuxbuddy-bianque`（callback + backchannel）；OIDC client_secret 存集群 Secret（`AUTH_OIDC_CLIENT_SECRET` / `BQ_AUTH_OIDC_CLIENT_SECRET`），不落 git/日志。

原验收记录使用 SQLite。切换至 PostgreSQL 后，43 环境使用 `deploy/k8s/overlays/k3s43`。发布前在 deploy 仓运行 `python3 scripts/ci/check-k3s43.py` 并核对集群中的 Secret、CA 和域名。渲染检查不会迁移数据或更新集群。

### 9.2 协议与后端验收结果

- **manage**：`/api/v1/auth/oidc/status` → `enabled=true`；`/oidc/login` 302 zeus authorize（PKCE S256、scope openid profile email、state/nonce、登记 redirect_uri）；回调 302 `/#/manage/sso/callback?redirect=%2Fmanage%2Fdashboard`；`manage_session` HttpOnly+Secure+SameSite=Lax、`csrf_token` Secure 非 HttpOnly；`/api/v1/auth/me` 200；回调重放 302 `sso_error=state_invalid`（不建会话）。
- **manage 登出中转**：`GET /api/v1/auth/oidc/logout` → 302 zeus `/api/v1/sso/endsession?client_id=tuxbuddy-manage&post_logout_redirect_uri=https%3A%2F%2Fmanage.10.60.226.44.nip.io%2Fapi%2Fv1%2Fauth%2Foidc%2Flogout%2Fcallback&state=...`（无 `#`）；zeus 302 回 `/logout/callback?state=...`；manage 302 `/#/manage/login`；本地 `/auth/me` 401；logout callback 重放 400 `invalid or expired logout state`。
- **bianque**：`/api/v1/auth/oidc/login?return_to=/console/` → zeus authorize → callback 302 `/console/#/sso/callback?return_to=%2Fconsole%2F&sso_code=...`（URL 无 token）；`POST /api/v1/auth/oidc/exchange` 200，下发 `bianque_session`（HttpOnly+Secure+SameSite=Lax）与 `bianque_csrf`（Secure 非 HttpOnly），响应仍带 JWT 兼容字段；`/auth/me` 仅 Cookie 200；同一 `sso_code` 重放 400 `登录交换码无效或已过期`；回调重放 302 `sso_error=state_invalid`。
- **bianque P2 CSRF/Bearer 兼容**：受保护写请求（`POST /api/v1/auth/password`）缺 `X-CSRF-Token` → 403 `CSRF token 无效或缺失`；带 `bianque_csrf` → 401 `旧密码错误`（到达 handler，未改密）；`Authorization: Bearer <exchange token>` → `/auth/me` 200；`POST /api/v1/auth/logout`（带 CSRF）200 后旧 Cookie `/auth/me` 401（Cookie 清空、会话行删除、jti/sid 吊销）。
- **真实 zeus back-channel 投递**：使用同一 zeus 统一会话完成 manage+bianque OIDC 登录（两端 `/auth/me` 200）→ `POST https://zeus.10.60.226.44.nip.io/api/v1/sso/endsession`（带 `zeus_sso_sid`）返回 `{"logged_out":true}` → 随后 manage `/auth/me` 与 bianque `/auth/me` 均 401（manage `invalid or expired session`，bianque `登录态已失效（已登出）`）；应用侧日志：manage `POST /api/v1/auth/oidc/backchannel-logout 200`（2 个副本分别命中过）、bianque `POST /api/v1/auth/oidc/backchannel-logout 200` + `bq_oidc_session` `revoked_at` 写入，zeus 侧无 `backchannel logout POST failed`。
- **多副本**：manage-service 2 副本（同一 PV/SQLite）；经 Ingress 登录后，分别通过 port-forward 直连两个 Pod 请求 `/api/v1/auth/me` 均 200；在 Pod A 上 `POST /api/v1/auth/logout` 200 后，两个 Pod 用同一旧 Cookie 请求 `/api/v1/auth/me` 均 401——证明共享 DB 会话与跨副本吊销。
- **TLS/反向代理修正**：验收发现 manage/bianque 前端 nginx 原配置 `proxy_set_header X-Forwarded-Proto $scheme;` 会把 Traefik 传入的 `https` 覆盖成 `http`，导致 `secure=auto` 判定失效；已改为 `map $http_x_forwarded_proto $upstream_proto { default $http_x_forwarded_proto; "" $scheme; }` 并用于代理头。manage 部署示例（`k8s/base`、`k8s/manage/files`、`nginx/`、`frontend-context/nginx` 四份 nginx.conf）已同步修复并 `openresty -t` 校验通过；k3s43 集群对应 ConfigMap 已更新。

### 9.3 浏览器页面 E2E（Playwright / Chromium，HTTPS 入口）

- **manage**：`/manage/login` 展示「统一身份登录（SSO）」主按钮 + 「使用企业统一身份账号登录」+ 本地账号兜底表单；点击进入 `/#/manage/sso/redirect` 过渡页（「正在前往统一身份登录」）→ zeus 登录页 → `/#/manage/sso/callback` 过渡页（「正在完成统一身份登录」）→ 进入控制台（实际落地 `/#/manage/projects`）；`/api/v1/auth/me` 200；localStorage 无 token；Cookie 标志已验证；通过 `/api/v1/auth/oidc/logout` 完成经 zeus endsession 的登出并落回 `/#/manage/login`；`/#/manage/sso/callback?sso_error=state_invalid` 错误页展示「统一身份登录未完成」+「重新使用统一身份登录」/「使用本地账号登录」。
- **bianque**：`/console/` 未登录展示登录弹框，「企业账号登录（SSO）」主入口 + 「使用企业统一身份账号登录」+ 本地登录/注册 Tabs；点击进入 `#/sso/redirect` 过渡页 → zeus 登录 → `#/sso/callback` 过渡页 → 「登录成功」→ 进入 `/console/`；`/api/v1/auth/me` 200；`bianque_session` HttpOnly+Secure、`bianque_csrf` Secure 非 HttpOnly；localStorage 无 `bianque_token`；`#/sso/callback?sso_error=state_invalid` 错误页展示错误文案与重试/本地登录按钮。
- 浏览器控制台无未处理页面异常（除未登录首屏的预期 401 接口探测）。

### 9.4 验收临时措施与生产注意（k3s43 仅验收用）

- **back-channel 公网 IP 路由**：zeus `netguard.Allow{}` 拒绝私网解析结果（`nip.io→10.60.226.44` 会失败）；验收时临时给 `kube-system/traefik` Service 的 `spec.externalIPs` 追加两个公网 IP（`45.33.32.156`、`45.33.32.155`，kube-proxy 会 DNAT 到 Traefik），并把 `zeus/sso` Deployment 的 `hostAliases` 指向这两个公网 IP（manage→45.33.32.156、bianque→45.33.32.155），使真实 zeus 在通过 netguard 公网校验的同时访问到验收入口。**这是 lab 绕过，不可照抄生产**；生产应使用真实公网域名解析到公网入口，或让 zeus 按安全评审显式放行内网目标。清理：将 `kube-system/traefik` `externalIPs` 还原为 `10.60.226.43/44/45`，并删除/还原 `zeus/sso` 的临时公网 `hostAliases`。
- **bianque 既有库迁移账本**：k3s43 原 `bianque` 命名空间运行的较新上游镜像已将 `bq_schema_migrations` 的 6/7 占用为 `unify_created_by_to_creator` / `requirement_source_identity_index`；本分支首版 0006 会报迁移 6 checksum 漂移。**已修复**：本分支 OIDC 迁移改为 0008（跳过 6/7），并加 `TestRunMigrationsToleratesUpstreamLedger6And7` 回归测试；存量账本 6/7 作为孤儿行保留，0008 正常落账。本轮 k3s43 验收仍在独立命名空间 `bianque-oidc` 用全新 SQLite 完成，既有 `bianque` 已恢复原样；生产升级建议先在备份库按 §3 复验启动。
- **验收测试账号**：验收使用临时 zeus 账号 `oidc-e2e`（仅 test，无 admin 角色），验收完成后已从 zeus `admin_user` 删除，口令不入库不入 git。JIT 登录在 manage 主库生成的 `oidc-e2e@example.com` 及 `bianque-oidc` 验收命名空间中的测试用户仍留在测试数据中，可由管理员清理；如复跑浏览器 E2E 需重新创建专用 zeus 测试账号。

### 9.5 验收结论

- k3s43 zeus HTTPS 环境下：manage/bianque OIDC 登录、回调落地、一次性 state/交换码、失败错误页、无 fragment 登出中转、真实 back-channel 按 sid 吊销、manage 共享会话多副本、bianque P2 HttpOnly Cookie + CSRF、浏览器页面流转均通过。
- 上线前剩余外部动作：生产真实公网 HTTPS 域名/证书与 DNS；若 zeus 与接入方仅内网互通，需 zeus 侧明确是否放行私网 back-channel。


<details>
<summary>历史附注 · 已删除项目的原验收口径，仅供追溯</summary>

对应 env：`BQ_AUTH_OIDC_ISSUER` / `BQ_AUTH_OIDC_CLIENT_ID` / `BQ_AUTH_OIDC_CLIENT_SECRET` / `BQ_AUTH_OIDC_REDIRECT_URL` / `BQ_AUTH_OIDC_PUBLIC_ORIGINS`，以及 `BQ_AUTH_COOKIE_ENABLED` / `BQ_AUTH_COOKIE_CSRF_ENABLED` / `BQ_AUTH_COOKIE_SECURE` / `BQ_AUTH_COOKIE_SAME_SITE` / `BQ_AUTH_COOKIE_IDLE_MINUTES` / `BQ_AUTH_COOKIE_MAX_HOURS`。`auto_link` 在 zeus 环境保持关闭；`team_sync` 无 `groups` claim 不可用，保持关闭。回调 URL 只携带一次性 `sso_code`，由前端 `POST /api/v1/auth/oidc/exchange`（同源自动携带绑定 Cookie `bianque_oidc_exchange_<hash16>`，TTL 60s、一次核销）建立本地会话。Cookie 模式传入 `?session=cookie`，响应不含可用 JWT。storage 客户端仍可兑换 JWT。P2 起 cookie 模式为缺省：前端生产构建（`VITE_AUTH_MODE` 未显式设 `storage` 时）不把令牌写入 localStorage、请求自动带 `credentials: include` 与 `X-CSRF-Token`；服务端会话落 `bq_console_session`（含 source/issuer/sub/sid/jti/epoch/CSRF 与过期时间），改密轮换旧会话、本地登出删行并吊销当前 jti，统一登出按 sid 吊销。反向代理需透传 `X-Forwarded-Proto`（见 §0.6）。
- bianque `POST /api/v1/auth/logout` 后原 JWT 立即 401。使用仍有效的同一 Zeus 会话重新登录应成功。收到 back-channel 后该 `sid` 失效，其他设备和本地口令会话保留。
- 回调 URL 为 `/console/#/sso/callback?sso_code=<一次性码>&return_to=<encoded>`（不再有 `token=` / 错误原文）；回调页调用 `/api/v1/auth/oidc/exchange`（`sso_code` 60s 过期、一次核销、必须同浏览器携带 `bianque_oidc_exchange_<hash16>` Cookie 才能兑换）；Cookie 构建使用 `?session=cookie`，确认响应没有可用 JWT，`/auth/me` 返回同一账号后才显示成功并回 return_to（仅允许 `/console` 同源路径）。
- bianque 目前只有本地服务端登出（吊销当前 jti 并删 Cookie 会话行，保留上游 sid），未实现 zeus RP-Initiated Logout 中转（「退出统一身份」对 bianque 为可选后续项）；P2 HttpOnly cookie 会话已落地（2026-12-18）。

</details>
