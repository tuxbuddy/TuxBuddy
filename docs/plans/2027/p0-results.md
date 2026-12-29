# 第一阶段 P0 验收与试用范围

[整体规划](README.md) · [任务分工](execution.md) · [原始基线](evidence.md) · [年度总议题 #36](https://github.com/tuxbuddy/TuxBuddy/issues/36)

**2026-12-27 UTC · A 组 9 项 P0 均已完成验收并回填原议题。** 本轮验证了独立安装、故障复测和回退，发现的授权与复测问题已在主分支修复。现有候选和已发制品仍有限制。本轮未发布新组合、重打历史标签或开通跨产品联动。

## 现在可以试什么

| 入口 | 本轮验证到哪一步 | 扩大使用前还需什么 |
| --- | --- | --- |
| [Manage 单机面板](https://tuxbuddy.github.io/deploy/guide/panel-recovery.html) | Linux arm64、Compose、SQLite、无 AI。历史重建与 0.4.3-rc.1 候选均完成新装和注册。另在副本验证升级、告警复测与回退 | 服务端 0.9.0 未包含 [#163](https://github.com/tuxbuddy/manage-service/pull/163)。用含修复的新制品复验重复采样和诊断对象绑定，再核对升级与恢复。生产库、其他架构和高可用单独验证 |
| [KuBuddy 独立集群](https://tuxbuddy.github.io/kubuddy/guide/quickstart.html) | 服务端与 Web 使用 0.6.2，Go SDK 使用 0.10.1。隔离试用，独立空库，重新登记授权，保留旧实例 | 0.6.0 和 0.6.1 都缺少[列表隔离](https://github.com/tuxbuddy/kubuddy-service/pull/152)及[撤权后页面清理](https://github.com/tuxbuddy/kubuddy-frontend/pull/122)。共享前在目标环境复测登录、跨命名空间拒绝、撤权与回切 |
| [Ark 资产示例](https://tuxbuddy.github.io/try/#ark) | 源码快照 [b46690f](https://github.com/tuxbuddy/ark/tree/b46690fe7ed868d5b0d84c9f6569da1df84d9f42)，内存示例有 24 台主机、3 位负责人 | 在 A08 复核真实同步、撤回和部门隔离 |
| [AI 服务独立启动](https://tuxbuddy.github.io/try/#ai) | v0.3.0 断网容器验证构建标识和健康接口，主分支已[修复构建](https://github.com/tuxbuddy/ai-service/pull/51) | 未调用模型。建议与告警的关联及真实模型评测分别按 B04、B09 验收 |

## 逐项复查

议题保留进展。报告链接指向记录实测结果或修订来源链接的具体提交。测试采用隔离环境和合成数据。耗时是本次观测值，不能据此承诺生产恢复时间。

| 任务与原议题 | 本次实测或决定 | 复跑与证据 |
| --- | --- | --- |
| A01 [TuxBuddy#36](https://github.com/tuxbuddy/TuxBuddy/issues/36) | Manage 只读观测集群。KuBuddy 独立负责集群写入、审批和审计。各自登录与回退，联动单独评审 | [ADR-0003](https://github.com/tuxbuddy/TuxBuddy/blob/711b6e9b2cb587b58d814131f702733a8f507bb7/docs/ADRs/ADR-0003-product-scope.md) · [维护分工](../../GOVERNANCE.md) |
| A02 [deploy#57](https://github.com/tuxbuddy/deploy/issues/57) | 历史清单与 release-v0.4.2 一致。原始 OCI 摘要未留存，重建包标作 0.4.2-replay.1。旧镜像冒用候选标签时打包失败 | [稳定输入](https://github.com/tuxbuddy/deploy/blob/e4bae0bbbda6a91738b0857d7e43da88fa871057/releases/stable.json) · [候选输入](https://github.com/tuxbuddy/deploy/blob/e4bae0bbbda6a91738b0857d7e43da88fa871057/releases/candidate.json) |
| A03 [TuxBuddy#36](https://github.com/tuxbuddy/TuxBuddy/issues/36) · [deploy#57](https://github.com/tuxbuddy/deploy/issues/57) | ai-service、Ark、kubuddy-service 的分发依据待确认，均排除在新增公开组合包外。限制离线包内容并检查新旧上游名，两套包各核验 9 个文件 | [制品登记](../../LICENSE-AUDIT.md) · [打包范围](https://github.com/tuxbuddy/deploy/pull/58) · [更名回归](https://github.com/tuxbuddy/deploy/pull/62) |
| A04 [kubuddy-service#149](https://github.com/tuxbuddy/kubuddy-service/issues/149) · [kubuddy-sdk#21](https://github.com/tuxbuddy/kubuddy-sdk/issues/21) | 0.6.0、0.6.1 各在 MySQL 8.0.46 和 PostgreSQL 16.16 空库首启、改密、重启。Go SDK 0.9.0、0.10.0、0.10.1 分别核对。切回原入口约 39.7 秒，三级对象 UID 一致 | [安装与回切](https://github.com/tuxbuddy/kubuddy-service/blob/b4717475b2f8c2461ba99c7d489928678c4400f6/docs/installation-check.md) · [三组配对记录](https://github.com/tuxbuddy/kubuddy-sdk/blob/a6b8abbb84dd5bdbc84d9fc24916e0e7d87fdd52/go/examples/release-pair/README.md) |
| A05 [kubuddy-frontend#119](https://github.com/tuxbuddy/kubuddy-frontend/issues/119) | 两版各 595/595 个静态文件与对应 ZIP 一致。修复后，管理员可见 3 条，受限用户 1 条，无角色 0 条。撤权后约 29.1 秒，Chrome 已清空详情，后退不再显示原对象 | [控制台检查](https://github.com/tuxbuddy/kubuddy-frontend/blob/ad6cf93c123332c936c74bab93802150b696c201/docs/browser-check.md) · [版本指南](https://tuxbuddy.github.io/kubuddy/guide/versions.html) |
| A06 [manage-agent#139](https://github.com/tuxbuddy/manage-agent/issues/139) | 旧宿主 v0.6.0 内置插件与 3fd5fa4 配 v0.2.0 独立插件完成两轮切换。缺失、禁用、拒绝和回退已测。重建的 10 个采集器与配置一致，CGO 宿主整文件摘要有差异 | [配对报告](https://github.com/tuxbuddy/manage-agent/blob/6cbdcaaeda24407cf40fa15aad3294637fcff9a4/docs/collector-pair.md) · [重建脚本](https://github.com/tuxbuddy/manage-agent/blob/6cbdcaaeda24407cf40fa15aad3294637fcff9a4/scripts/ci/collector-pair.py) |
| A07 [manage-service#159](https://github.com/tuxbuddy/manage-service/issues/159) | 同一轮回放的 4 条告警、4 个复测任务共 5 次尝试，改善 1、未改善 2、证据不足 2。人工关闭不记恢复。API、页面和原始样本逐项核对 | [复盘](https://github.com/tuxbuddy/manage-service/blob/59c28163dfc64295c74b9efa56780a615668dee0/docs/verification-replay.md) · [逐点数据](https://github.com/tuxbuddy/manage-service/blob/59c28163dfc64295c74b9efa56780a615668dee0/docs/verification-replay-2026-12-27.json) · [按告警绑定](https://github.com/tuxbuddy/deploy/blob/802149bf782d39a7131ca70ab8bfa5a73fa60dc0/scripts/e2e/first-diagnosis.sh) |
| A10 [deploy#57](https://github.com/tuxbuddy/deploy/issues/57) | 在停写备份副本将服务端 0.4.2 直升 0.9.0，控制台 0.6.0 升至 0.7.0。新旧 Agent 沿用同一身份。模拟启动失败后分别验证同卷回退与空卷恢复 | [步骤与数据](https://github.com/tuxbuddy/deploy/blob/9d68b13ce066ffde423cc7cb905099c12d0db5ee/docs/panel-recovery.md) · [只读检查器](https://github.com/tuxbuddy/deploy/blob/9d68b13ce066ffde423cc7cb905099c12d0db5ee/scripts/check_panel_recovery.py) |
| A11 [官网#4](https://github.com/tuxbuddy/tuxbuddy.github.io/issues/4) | 四条正式入口和备用页均通过。Chrome 在本地模拟四次主链接失效，备用页均返回 200。复查 13 条旧路径跳转和 0.6.0 历史页 | [站点记录](https://github.com/tuxbuddy/tuxbuddy.github.io/blob/6ad85efd11390b6c422f3c7b91cf96719518fc05/README.md) · [集群文档](https://github.com/tuxbuddy/kubuddy/pull/15) · [线上检查](https://github.com/tuxbuddy/tuxbuddy.github.io/blob/6ad85efd11390b6c422f3c7b91cf96719518fc05/.github/scripts/check-guides.py) |

**KuBuddy 回切前先保留制品。** 本轮使用的服务端 0.5.5、Web 0.5.3 和 Go SDK 0.9.0 的历史标签已无法从现仓解析。[原始记录](evidence.md) 保留对应提交，源码链接不能替代原二进制、ZIP 或备份。当时复核的[Go 样例](https://github.com/tuxbuddy/kubuddy-sdk/blob/d037a50bef5e22974c4b988f66713e191c9ce945/go/examples/release-pair/README.md)单独验证 v0.10.1，构建与模块校验通过。三组配对表仍按 A04 的验收快照查阅。

## 两个容易误判的结果

- **告警状态与复测结论分开读。** 一条告警的 CPU 限流比例在复测前后均为 45%，人工关闭后复测仍是未改善。另一条告警曾自动恢复，重试仍未改善。缺测时保留无法判断。源码回归覆盖重复低值、对象重建和跨范围样本，发行版仍需复验。
- **任务编号相同也要核对内容。** 只退镜像，74.498 秒完成新任务，两个原任务都在。另建空卷从快照恢复，74.713 秒完成新任务，快照后约 16 分 38 秒的写入不在恢复点。新任务复用了编号 2，载荷和创建时间不同。回退前应留存故障时副本，便于核对差异。

## 仍在跟踪

- [TuxBuddy#36](https://github.com/tuxbuddy/TuxBuddy/issues/36) 保留各接口的 L2 评审及 C09 发布依据。[deploy#57](https://github.com/tuxbuddy/deploy/issues/57) 留给 C03 组合核验，[kubuddy-sdk#21](https://github.com/tuxbuddy/kubuddy-sdk/issues/21) 留给 B08 双集群验证。工具链升级沿用 [kubuddy-frontend#62](https://github.com/tuxbuddy/kubuddy-frontend/issues/62)。
- 第一阶段另有两项 P1。A08 核对 [Ark 归属](https://github.com/tuxbuddy/ark/issues/5)、[个人终端](https://github.com/tuxbuddy/ai-agent/issues/19) 与[组织约定](https://github.com/tuxbuddy/TuxBuddy/issues/38)。A09 由 [manage-frontend#40](https://github.com/tuxbuddy/manage-frontend/issues/40) 记录 5 名首次使用者的独立操作。自动化回放不计入新手样本。
