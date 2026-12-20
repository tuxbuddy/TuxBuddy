# ark(CMDB)v1 设计 — yi-nology org 独立仓库

- 日期:2026-12-19(2026-12-20 修订:org 归属定 yi-nology)
- 状态:Draft(方向已定:yi-nology org 独立仓库、拉模式同步、YAGNI 范围;仓库名 ark 为推荐待确认,备选 yi-nology/cmdb;ci_change_log 可在审阅时去掉;其余各节为设计基线)
- 节奏:实现未开始;审阅通过后走 writing-plans 出实现计划,再动工
- 范围:新建独立 CMDB 服务仓库,覆盖数据模型、manage-service 主机数据拉模式同步、API、内嵌前端页、认证、部署与验收
- 相关定位决策:TuxBuddy 产品线定位为 AI 原生 Linux 可观测与诊断生态,明确 NOT a CMDB;本设计将 CMDB 独立成 yi-nology org 内的姊妹项目,不进 TuxBuddy 产品线
- 实现追踪:待建仓后开 issue 追踪

## 0. 背景与目标

- 运营真实环境:prod-home(10.10.10.20,20 集群),已部署 zeus(SSO/IAM)、bianque(告警)、manage 控制面 + manage-agent(主机 agent)
- 需要资产台账:主机/集群/应用/负责人及其关系,变更可回溯
- 已定方向:独立仓库(方案 A),YAGNI 范围;曾考虑 manage 加资产模块(与定位决策冲突,否决)与 CMDB-as-code(YAML+git,作为轻量替代路径记录在案)
- 验收标准:部署到 10.10.10.20 后,`GET /api/v1/cis?type=host` 返回 20 集群的主机台账;手工维护 cluster/app/owner 及 belongs_to 关系;属性变更可在 change log 回溯

## 1. 定位与命名

- org `yi-nology`(2026-12-20 定案),repo `ark`(名待确认);README 定位:轻量 CMDB 服务,yi-nology 生态——与 kubuddy(K8s 多集群管控)、bianque(诊断告警)并列的运维工具
- TuxBuddy 产品线定位不变(NOT a CMDB 决策不受影响);ark 跨 org 集成:吃 manage-service 主机数据、接 zeus OIDC,均走 API 契约,repo 归属不影响;镜像发布走 ghcr.io/yi-nology(prod-home 现有拉取链路);代码仍共享 oekit/pkg 库
- 若最终不用 ark 这个名字,改名成本 = 改本文档(实现未开始)

## 2. 技术栈与骨架

- Go 1.27 + Hertz + oekit(bootstrap / gormx / logx / hertz / authx)+ GORM;SQLite 默认 / MySQL 生产(照 manage-service docs/DATABASE.md 惯例)
- IDL-first openapi 契约(idl/ → gen → routes.json,openapi.json embed,照 manage-service docs/OPENAPI.md 惯例)
- cmd/ + internal/ 布局;Dockerfile、VERSION、CHANGELOG.md、configs/、deploy/(compose 片段)
- HTTP 客户端与重试一律用 pkg/oekit 现成库(httpjson.DoRaw、retry.Poll/Do),不手写(照 2026-12 de-手写 retro 方向)
- 前端:服务内嵌静态页(embed.FS,无构建链)

## 3. 数据模型

### 3.1 表结构

- `ci_type`(id, code unique, name, auto_sync bool——host=true 其余 false)
- `ci`(id, type_id FK, name, attributes JSON, status active/retired, discovered bool, first_seen, last_seen, created_at, updated_at;unique(type_id, name))
- `ci_relation`(id, src_ci_id, dst_ci_id, kind=belongs_to, created_at;unique(src,dst,kind);DAG 容环)
- `ci_change_log`(id, ci_id, ci_name, field, old_value, new_value, source manual/sync, actor, created_at;index(ci_id, created_at))

### 3.2 v1 四类 CI

- **host**(auto_sync=true,同步建档):attributes: hostname, ip, os, kernel, cpu, memory, agent_version, manage_host_id, last_heartbeat_at
- **cluster**(手工):name, description;belongs_to owner
- **app**(手工):name, description;belongs_to cluster
- **owner**(手工):name, contact(email/phone), team

### 3.3 规则

- host CI 唯一键:attributes.manage_host_id(兜底 hostname+ip)
- sync 只写 discovered CI,永不覆盖手工 CI
- 手工 host 与同步 host 同名冲突:同步侧跳过该主机 + warn 日志,提示人工合并
- belongs_to 环检测:插入前,沿 dst 方向 DFS,若 dst 可(传递)到达 src → 409 relation_cycle
- ci_type.code 四类在建仓迁移时 seed;ci_type.auto_sync 决定 sync 路径

## 4. 数据接入:拉模式,零改动 manage/agent

- ark 内置同步循环:默认每 5 分钟(可配)调 manage-service 主机清单 API(端点与字段在实现计划阶段确认,见 §9)
- 首次 sync 全量 upsert;`POST /api/v1/sync` 手动触发(首次建档与调试用)
- manage-service 不可达:retry 库退避重试,已有数据不受影响,仅 warn 日志,不影响 ark 自身 API 可用性
- 拉模式理由:推模式要改 manage-service(该仓另有未推送分支在跑,并行会话纪律);拉模式让 ark 自治;台账不需要秒级实时
- sync 只写 discovered CI;手工 CI 同步永远不碰(§8 测试覆盖)

## 4.1 同步配置(计划阶段定 config key 形态)

```yaml
sync:
  enabled: true
  interval: 5m
  endpoint: <manage-service base URL>
  auth: <服务间认证方式,计划阶段确认>
```

## 5. API + 认证

- `GET /api/v1/ci-types`
- `GET /api/v1/cis?type=&status=&q=&page=&page_size=`(q: name/ip 前缀或精确匹配)
- `GET /api/v1/cis/{id}`(属性 + 双向 relations + 最近 100 条 change log)
- `POST /api/v1/cis`(仅手工类型;host 类型 → 409 host_not_manual)
- `PUT /api/v1/cis/{id}`:手工 CI 全字段;discovered host 仅允许 status 与 attributes.note,其余 → 409 discovered_readonly
- `POST /api/v1/cis/{id}/relations`、`DELETE /api/v1/cis/{id}/relations/{rel_id}`
- `POST /api/v1/sync` 手动触发同步
- 错误结构照 manage-service 契约惯例(code/message),错误码:relation_cycle / host_not_manual / discovered_readonly / sync_source_unreachable
- 认证:zeus OIDC + HttpOnly cookie session(照 bianque P2 模式)
- v1 权限:单角色,登录即可读写;RBAC 不做

## 6. 前端(内嵌极简静态页)

- Hertz 静态文件(embed.FS)单页:资产列表(过滤 type/status/q/分页)+ CI 详情(属性 + 双向 relations + change log 时间线)+ 手工 CI/关系表单
- OIDC 发起/回调:照 zeus 对接标准的 redirect/callback 页模式(hash 路由 #/sso/redirect、#/sso/callback)
- 无构建链、无新前端仓;长大再抽前端仓
- manage-frontend 加页方案已否决(跨服务 session + 要动有未推送分支的仓)

## 7. 部署

- Dockerfile + deploy/ compose 片段;与 manage 同机部署(10.10.10.20),复用 zeus OIDC client 登记与 env 注入
- SQLite 文件挂卷;生产可切 MySQL
- 照 deploy-panel.md 单机模式;logx 结构化日志照惯例;metrics/tracing 列为 v1.5

## 8. 测试与验收

- 单测:sync upsert 幂等(重复同步不重复建档、内容未变不写 change log)、手工 CI 不被 sync 覆盖、同名冲突跳过+warn、belongs_to 环 409、API 基本契约测试
- 验收清单(10.10.10.20):
  1. `GET /api/v1/cis?type=host` 返回 sync 建档的主机台账
  2. 手工建 cluster/app/owner + belongs_to 关系可建;构造环 → 409
  3. 改属性后 change log 有记录;内容未变的同步不写 log
  4. zeus OIDC 登录/登出(back-channel)走通

## 9. 开放确认项(实现计划阶段)

1. manage-service 主机清单 API 端点/字段/服务间认证(优先复用现成机制;若仅支持用户会话认证,评估服务账号或 API key)
2. ark 的 zeus OIDC client 登记信息(部署时在 zeus 侧登记 redirect_uri / backchannel_logout_uris)
3. 仓库名定案(ark vs cmdb;spec 通篇用 ark,改名 = 改本文档)

## 10. v1 不做清单(YAGNI)

机房/机柜/网络设备/中间件 CI 类型、变更流程/工单、全文检索、SSH/SNMP 自动发现、属性 schema 强校验、在线状态时序与告警(那是 TuxBuddy/bianque 的活)、RBAC、多租户、i18n、构建链前端、开源发布流程(README 先按姊妹项目写,发布流程 v1 稳定再议)

## 11. 已否决方案(记录在案)

- manage 加 asset 模块:与"TuxBuddy NOT a CMDB"定位决策直接冲突;manage-service 另有未推送分支,不加范围
- CMDB-as-code(YAML+git):作为轻量替代路径记录在案,需求长大可平移数据模型
- ark 放 tuxbuddy org:需"姊妹项目"解释,品牌叙事不如 yi-nology 顺(kubuddy/bianque 同 org、ghcr 链路现成);2026-12-20 改定 yi-nology
- push 模式 sync:要动 manage-service,违反零改动约束,否决
