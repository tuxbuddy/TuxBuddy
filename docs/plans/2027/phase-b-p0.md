# 第二阶段 P0 实测与准入结论

[整体规划](README.md) · [执行清单](execution.md) · [原始基线与 12 项门槛](evidence.md) · [年度总议题 #36](https://github.com/tuxbuddy/TuxBuddy/issues/36)

**2026-12-28 UTC。四项 P0 都有可复核的结果，现有证据不足以扩大试点或批准发布。** 千节点错峰稳态达到本轮延迟目标，集中突发超标。采样得到的整组 RSS 低于预算，活跃中继的单核 CPU 超标。跨产品关联暂缓，通用主机操作的审批覆盖仍有缺口。

| 工作 | 本轮结论 | 交付记录 |
| --- | --- | --- |
| B01　千节点 | 两种数据库均完成 30 分钟稳态和突发对照。三副本接管未测 | [报告与原始数据](https://github.com/tuxbuddy/manage-service/blob/6ad229212d2270e9b99f62558748c9a9c1132b70/docs/reports/b01/README.md) · [#118](https://github.com/tuxbuddy/manage-service/issues/118) · [PR #168](https://github.com/tuxbuddy/manage-service/pull/168) |
| B02　节点开销 | 完成 11 段采样。活跃开销超标，满载后存在丢失 | [报告与曲线](https://github.com/tuxbuddy/manage-agent/blob/8889c3ecba18d3aaa7856e73484a25ff23b50012/docs/reports/b02/README.md) · [#127](https://github.com/tuxbuddy/manage-agent/issues/127) · [#138](https://github.com/tuxbuddy/manage-agent/issues/138) · [PR #144](https://github.com/tuxbuddy/manage-agent/pull/144) |
| B05　集群和用户归属 | 只读观察链完成隔离验证。允许试点的版本为空 | [KuBuddy 证据](https://github.com/tuxbuddy/kubuddy-service/blob/c07df6f7d99f0241bb6d41e3421ef0870e64c6a5/docs/observer-identity.md) · [#150](https://github.com/tuxbuddy/kubuddy-service/issues/150) · [#47](https://github.com/tuxbuddy/TuxBuddy/issues/47) · [RFC-0004](../../RFCs/RFC-0004-workload-host-evidence.md) |
| B06　审批与审计 | 建议逐次审批的 20 类动作中，1 类强制一次性凭证，0 类强制独立双人复核 | [矩阵与隔离回放](https://github.com/tuxbuddy/manage-service/blob/67910eb56229668c740c32ccb01500c9b0f941be/docs/reports/b06/README.md) · [#160](https://github.com/tuxbuddy/manage-service/issues/160) · [#35](https://github.com/tuxbuddy/TuxBuddy/issues/35) · [PR #169](https://github.com/tuxbuddy/manage-service/pull/169) |

## 千节点在什么负载下达标

[B01 两个独立作业](https://github.com/tuxbuddy/manage-service/actions/runs/52218760042) 都使用 [A10 候选清单](https://github.com/tuxbuddy/deploy/blob/58896d547b145e16489c1433e360a6ddfc3dc32e/releases/candidate.json) 中 Linux arm64 的 manage-service v0.9.0 制品、一个服务副本和 Redis。每档有 1,000 个独立注册的模拟节点，每 60 秒一次心跳。下表取该窗口各接口成功请求 P99 的最大值，单位为毫秒。没有样本的接口不参与取最大值。

| 空库 | 稳态请求数 | 错峰稳态 | 加空闲终端轮询 | 集中突发 | 突发窗口内返回的模拟回执 |
| --- | ---: | ---: | ---: | ---: | ---: |
| MySQL 8.0.46 | 825,899 | 13.94 | 39.62 | 1,746.63 | 10 / 300 |
| PostgreSQL 16.16 | 825,875 | 32.57 | 259.53 | 1,771.83 | 0 / 300 |

每档合计 1,110 条只读配置任务和创建审计，11,100 个目标与回执逐一吻合，HTTP 错误、业务错误、超时和 429 均为 0。两库突发时剩下的回执都在排空期返回。PostgreSQL 在突发窗口无回执延迟样本。负载与服务同机，模拟节点没有真实执行器。队列采样无法替代外部告警送达记录。

**门槛 1 只取得稳态支持。** 先验证分散重连、数据库等待和排队开销，再复跑两库相同突发。门槛 3 与 7 仍要由 C01 逐次核对接管、在途尝试、实际副作用与客户端中断。

## 故障期间节点的资源开销

[B02 复跑](https://github.com/tuxbuddy/manage-agent/actions/runs/52233857629/job/161527589963) 用同一构建、三个独立 cgroup 和 587 个采样点，对比 [A06 配对](https://github.com/tuxbuddy/manage-agent/blob/8889c3ecba18d3aaa7856e73484a25ff23b50012/docs/collector-pair.md) 的基础采集、中继及内层关闭的可选安全插件。首次测量中的合成事件时间不符合候选契约。两轮宿主源码相同，独立构建的文件摘要不同。[首次失败](https://github.com/tuxbuddy/manage-agent/blob/8889c3ecba18d3aaa7856e73484a25ff23b50012/docs/reports/b02/initial/series.svg) 单独留存，不与复跑样本合并。

| 复跑阶段 | 整组 RSS 峰值 MiB | 单核五分钟最高均值 | 判读 |
| --- | ---: | ---: | --- |
| 基础采集 | 33.445 | 0.1750% | 两项低于预算 |
| 空闲中继 | 41.031 | 0.1740% | 两项低于预算 |
| 轻载中继，每秒约 2 次回显 | 46.645 | 0.3764% | 只验证这一档 |
| 活跃中继，每秒约 10 次回显 | 46.852 | 1.1299% | CPU 超标 |
| 满载 | 48.141 | 1.3095% | CPU 超标，两类内存队列和落盘均触顶 |
| 恢复上报 | 47.746 | 1.2898% | CPU 超标，服务端发生 112 次限流 |
| 停止回显 | 47.414 | 0.1711% | 310 秒末 RSS 仍为 44.309 MiB，高于最初空闲峰值 |

[完整曲线](https://github.com/tuxbuddy/manage-agent/blob/8889c3ecba18d3aaa7856e73484a25ff23b50012/docs/reports/b02/repeat/series.svg)中，插件断报和满载各持续 310 秒。解除断报时有 631 条积压，第 70 秒首次观察到全空，第 80 秒确认。704 条合成事件中 474 条入库、230 条淘汰。380 条合成指标中 154 条确认、226 条缺失，另丢弃 5 条背景指标。中继重启后 1.298 秒恢复回显，期间 12 次回显失败。

**门槛 4 未过。** 先复核中继每连接开销、补发限速和缓存容量，再做同构建长稳。可选安全插件仅测内层关闭，整组峰值比空闲中继高 3.840 MiB。第 5 次受控退出后熔断。本轮未测实际内核探针、BPF map 占用或检测引擎。46 型消息在候选宿主只归入指标队列，v0.9.0 服务端拒绝该类型，正向接收仍待 C06。

## 同一个用户打开同一个对象需要哪些证明

[KuBuddy #157](https://github.com/tuxbuddy/kubuddy-service/pull/157) 合入的用例通过受限 RPC、内存 SQLite 与回环 HTTPS 核对对象树。只有 Deployment 权限、选错授权目标或撤销策略后，均未读取上游明细。Pod 同名重建后只见新 UID，旧选择必须失效。登记行和节点名不足以证明历史集群、主机和容器的关系。本轮没有连接真实集群。

[关联提案 #57](https://github.com/tuxbuddy/TuxBuddy/pull/57) 与[通用用户标准 #58](https://github.com/tuxbuddy/TuxBuddy/pull/58) 均已合入文档，状态为 Review。以值班人员从 KuBuddy 查看一条 Manage 主机证据为例。

1. 两个产品可以信任同一 OIDC 身份提供方，各自登记客户端、保存登录会话。依照 [RFC-0005](../../RFCs/RFC-0005-user-identity.md)，先校验签发者和主体，再用组织内经复核的 `person_id` 确认同一人。不同主体缺少绑定时停止，邮箱或同名账号不能自动合并。
2. KuBuddy 在当前用户范围复核命名空间、根对象、控制者链与 Pod UID。Manage 在自己的会话复核项目和主机，按事件时间核对唯一有效的集群绑定、节点 UID 和完整容器实例。任一端撤权、对象重建或缺历史证据时停止返回详情。
3. 登录成功不授予跨产品角色。两个账号属于同一人时也不算独立审批。[样例复核 #59](https://github.com/tuxbuddy/TuxBuddy/pull/59) 将 [36 个场景](../../RFCs/examples/user-identity-v1.json) 与 37 个字段缺失反例加入文档 CI。可在组织仓根目录运行 `python3 scripts/check-identity-examples.py`。

**门槛 2 仍缺多集群实证。** 两侧维护者 L2 采纳、B08 同名重建与跨站撤权验证完成后才能讨论 C04。未修改身份提供方、账号、会话或生产权限。

## 可以放开哪些主机操作

B06 将 8 个通用运维动作展开为 15 类，另计命令、交互终端、高危网络诊断、漏洞修复与基线扫描。分母按建议逐次审批的操作类别统计，与线上执行次数分开。现有高危网络诊断强制一次性凭证，其他 19 类没有同等证据。候选源码通过 30 个选定用例，主线通过 34 个，节点通过 4 个。各版本覆盖范围见[逐项结果](https://github.com/tuxbuddy/manage-service/blob/67910eb56229668c740c32ccb01500c9b0f941be/docs/reports/b06/results.json)。

- 在隔离回放中，过期、重放、换目标、改参数和无权请求都被拒。诊断任务 1、尝试 1 的迟到成功回执使未决任务收敛，同对象的新旧均值均为 60，复测仍判未改善。
- 控制面给出任务后，节点仍可拒绝。启用和停止可选插件均收到拒绝原因。失败目标再次尝试时使用新的编号，未决和已成功目标不重发。
- **门槛 8 未通过，门槛 10 仍待发布核查。** 继续限制高风险作业。补丁试点须限定发行版、版本和软件源快照，先单机预览，独立审批后遇错暂停，按原发现复扫，重启单独授权。本轮没有执行安装、修补或生产命令。

## 从实测到合入

[manage-agent #144](https://github.com/tuxbuddy/manage-agent/pull/144) 的节点测量与复跑工具已合入。[manage-service #168](https://github.com/tuxbuddy/manage-service/pull/168) 和 [#169](https://github.com/tuxbuddy/manage-service/pull/169) 的报告与测试可从上表的固定提交读取。两条 PR 仍待合入。常规 GitHub 检查在获取主线依赖 Zeus SDK v0.2.0 时失败。按[组织贡献流程](../../GOVERNANCE.md#4-贡献流程)，需恢复可信的依赖来源或运行环境，再按当前主线重跑 CI。未上传私有模块或更改访问控制。

将两条 PR 的变更叠加到 [e09a880](https://github.com/tuxbuddy/manage-service/commit/e09a880a0667fb4c21c1c1305a02868218db9615)，使用 macOS arm64、Go 1.27.5 和本机已有缓存联合验证。构建、vet、含测试的 57 个包、CI 指定的 7 个竞态测试包、SDK 契约和覆盖率检查均通过。语句覆盖率 35.9%，仓库下限 20%，golangci-lint v2.16.0 检查新增问题 0。本地验证未覆盖全部远端作业，也未替代 Linux 候选制品实测。

版本、原始样本、异常和复跑入口见上表固定提交。跨阶段议题继续保留原来的未完成检查项，未把本次隔离实测折算为年度发布门槛已通过。
