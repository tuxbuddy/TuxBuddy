# 第三阶段 P1 · 跨产品验证与停用条件

[年度总议题 #36](https://github.com/tuxbuddy/TuxBuddy/issues/36) · [执行清单](execution.md) · [第二阶段 P1](phase-b-p1.md) · [第三阶段 P0](phase-c-p0.md)

**2026-12-29 UTC · C06 完成年度样例验收。C04、C05、C07、C08 已交付离线评审材料或浏览器原型，线上试点仍关闭。** KuBuddy 与 Manage 保留各自的入口和授权。这些记录不改变发布候选、默认开关、真实支持范围或 C09 的 12 项门槛。A09 继续暂停。

## 本轮可复核的结果

| 工作 | 证据与结果 | 尚未满足的条件 |
| --- | --- | --- |
| C04 · [从工作负载选择事件](https://github.com/tuxbuddy/kubuddy-service/issues/150)与[核对主机](https://github.com/tuxbuddy/manage-service/issues/162) | [来源记录](https://github.com/tuxbuddy/kubuddy-service/blob/6970ddad925185fd47fcac007ea6f43b12593319/scripts/review/c04/README.md)与[目标记录](https://github.com/tuxbuddy/manage-service/blob/edd63b9a4d2660989dc51519125440931f91f93d/scripts/review/c04/README.md)匹配 9 个原始窗口。24 个来源拒绝加 36 个接收方反例均无详情 | [组织 #47](https://github.com/tuxbuddy/TuxBuddy/issues/47) 采纳、真实双边授权、历史存储和一次性兑换 |
| C05 · [告警、建议与复测](https://github.com/tuxbuddy/manage-service/issues/161) | [固定快照和回归](https://github.com/tuxbuddy/manage-service/blob/19301faf1c4b5c3e75561ed0c4d07ac1670c3423/scripts/review/c05/README.md)保留同一告警与独立尝试。40 次并发仅模拟发送一次，3 个过期答复中的 15 次引用全部拒绝 | [组织 #37](https://github.com/tuxbuddy/TuxBuddy/issues/37) 采纳、模型校准、跨进程去重和真实留存 |
| C06 · [安全事件样例](https://github.com/tuxbuddy/TuxBuddy/issues/35) | [五仓对照](https://github.com/tuxbuddy/deploy/blob/bd0b905a7286b6b602211113cac6e9133743c3c5/scripts/ci/c06/README.md)中，12 条合成输入在测试台账入账 5 条，重复 2 条，无效 5 条。测试告警 3 条，全量重投新增 0 条 | 常规通道、正式分级、真实引擎、审批与部署验收。候选插件包不含本次传感器 |
| C07 · [工作负载到主机往返](https://github.com/tuxbuddy/kubuddy-frontend/issues/120) | [浏览器记录](https://github.com/tuxbuddy/kubuddy-frontend/blob/e320070f00ee701c2c1a29a3d9c99c937d7f2da3/tools/c07/report.json)与[逐集群复算](https://github.com/tuxbuddy/deploy/blob/359a4f25470da12c9d588bb46daad0f39b55bc8a/scripts/ci/c07/README.md)对齐，9/9 正确往返，13 类不可用场景均无目标详情 | C04 真实联调、现场返回与撤权，以及 [deploy#34](https://github.com/tuxbuddy/deploy/issues/34) 至少十集群验收 |
| C08 · [核对引用和人工判断](https://github.com/tuxbuddy/manage-frontend/issues/41) | [浏览器记录](https://github.com/tuxbuddy/manage-frontend/blob/732add820761fde0d405818b0d5677e4cbedcce0/review/c08/report.json)中，选全时 3/3 可核验，原文、意见、复测分别显示。缺少一条引用时隐藏原答 | C05 实际关联、[B09](https://github.com/tuxbuddy/ai-service/issues/20) 达标与真实用户验证 |

## 何时停止展示

**无法确认原对象或原时段的权限时，清空详情。** [通用用户草案](../../RFCs/RFC-0005-user-identity.md) 提议用已核验的签发者和主体识别账号。每个产品分别维护本地会话与授权。相同显示名、邮箱或一方能读取都不构成授权。身份域、部门、项目、主机或登记变化时须重新核实。项目迁移的[数据库回归测试](https://github.com/tuxbuddy/manage-service/blob/edd63b9a4d2660989dc51519125440931f91f93d/internal/app/k8s/history_review_test.go)说明，当前归属会变，不能反推事件发生时的归属。

**证据与确认的快照不符时，隐藏原建议。** [单告警建议草案](../../RFCs/RFC-0006-alert-advice.md)要求确认拟发送的最小字段。漏选、过期、窗口错误、对象被换或支持关系变化时，不显示依赖它的判断。超时查原请求，停用后丢弃迟到结果。只有仍获本地授权的用户能独立查看诊断与复测，人工采纳不能关闭告警。

### C04 和 C07 · 查清旧 Pod 归属

1. [B08 两站原件](https://github.com/tuxbuddy/deploy/blob/e24f4a341b906a82491f5e984f1968c95b9b1002/scripts/ci/b08/README.md)来自两套临时 kind 集群。A 一次受限脉冲增加 41 个节流周期，B 前后对照均为 0。观察者共读 166 次、写 0 次，测试准备另计。9 个有效窗口无漏采，停用 CRI 的 18 次对照无解析结果。原件来自节点 `cpu.stat`，主机代号由实验环境提供。
2. 按[工作负载与主机证据草案](../../RFCs/RFC-0004-workload-host-evidence.md)离线复算，时间窗左闭右开。同一进程 40 次并发只有一次消费成功。E06 晚到 17.57 秒，仍返回旧对象。缺少历史链时拒绝，不能移到同名新根 E07。
3. 从[控制台回放目录](https://github.com/tuxbuddy/kubuddy-frontend/blob/e320070f00ee701c2c1a29a3d9c99c937d7f2da3/tools/c07/REVIEW.md)打开独立页面。先用关闭状态核对单站，再选双端授权。按完整 UID、容器和纳秒时刻对账。改动 12 个匹配字段或重复回执均拒绝。换站、关停、回程撤权和回程重建都不回显旧详情。打开和返回中位数分别为 66、69 ms。取自离线浏览器驱动，未测真实跳转、网络或人员耗时。

### C05 和 C08 · 把解释与复测分开

在[告警回放目录](https://github.com/tuxbuddy/manage-frontend/blob/732add820761fde0d405818b0d5677e4cbedcce0/review/c08/README.md)打开独立页面。选择已授权示例，检查快照后确认。E71 等待 P95 为 40 ms，E75 节流增量为 94 次。E89 宿主平均 CPU 为 38%，削弱持续整机饱和的解释。缺少并发与变更记录，仍需人工核对。删减宿主字段后必须重新确认。E75 过期时只有 2/3 可核验，整条建议停止显示。

- 同一告警的诊断 D 第 2 次尝试与复测 T 分开编号。人工意见独立追加。关闭模型时仍能检查本地证据。改变部门、撤权、主机迁移会清除原内容。
- T 的四个独立对照为 40 → 16 ms 仍高于 10 ms、40 → 40 ms 未改善、后窗无采样、处置结束晚于后窗开始。后两项无法判定。这四项没有组成连续的现场处置。
- 从确认到原答可见 211 ms，从确认到打开首条证据 330 ms。包含固定演示延迟和驱动开销。模型调用 0 次，未改变 B09 的 2/12 结果。

### C06 · 先核对现有通道

| 分工与议题 | 已核对的范围 |
| --- | --- |
| [插件 #9](https://github.com/tuxbuddy/manage-plugins/issues/9) | [清单、能力矩阵和样例](https://github.com/tuxbuddy/manage-plugins/blob/392afa964864a29a2b8a5869334d0ea86047dc09/security-sensor/testdata/c06/README.md)固定两层开关，均默认关闭。缺少必要能力时不采集。指定引擎也必须检查能力。该样例议题已关闭 |
| [宿主 #138](https://github.com/tuxbuddy/manage-agent/issues/138) | [Linux arm64 隔离驻留](https://github.com/tuxbuddy/manage-agent/blob/44332ae0ee32b4d6b509490014c896a2614f87a0/docs/reports/c06/README.md)对内层关闭、能力不足各测 63 点。峰值 RSS 为 4.328 和 4.527 MiB，首样后 CPU 增量低于计量分辨率，两组输出均为 0 字节。未测真实引擎开销 |
| [服务 #153](https://github.com/tuxbuddy/manage-service/issues/153) | 常规流未自动转发。用既有编码器独立封装的 12 个 46 型帧仍归入指标，服务端现有解码器均拒绝。[独立测试台账](https://github.com/tuxbuddy/manage-service/blob/96a18e8dd1bb62a18d37388f8981b0252c557d52/internal/app/testdata/c06/README.md)另验 34 条审计，含 5 次拒绝。现有外部告警把 high 映射为 warning |
| [检索 #39](https://github.com/tuxbuddy/manage-frontend/issues/39) | [离线检索](https://github.com/tuxbuddy/manage-frontend/blob/5367ec64884da3a529f81d0642914d212678cbc6/review/c06/README.md)只交付裁剪后的 4 个事件。S101 与 S104 各能从告警回到原记录，其他项目的 S105 未进入该页面样本 |
| [部署 #52](https://github.com/tuxbuddy/deploy/issues/52) | [构件、支持档位与停用清单](https://github.com/tuxbuddy/deploy/blob/bd0b905a7286b6b602211113cac6e9133743c3c5/docs/security-events.md)分开记录合成能力、隔离驻留和待测真机。0.4.3-rc.1 锁定的插件 v0.2.0 缺少该传感器。没有 A、B 档真实引擎和规则验收或误报分母 |

## 固定记录的复跑顺序

各仓按上表原件链接取相应提交，在各自仓库根目录执行。使用 Python 3.11 或更新版本。浏览器测试沿用各仓锁定的开发依赖和 Playwright，可设置 `CHROME_BIN` 指向已有 Chromium。同仓涉及多次提交时，使用本表涉及的最后一次合入版本即可一并复跑。对照原件时将同名仓库放在一个父目录下，保留完整 Git 对象和 `manage-plugins` 的 `v0.2.0` 标签。下列命令不启动集群或模型。

| 仓库 | 命令 |
| --- | --- |
| kubuddy-service | `python3 -B scripts/review/c04/replay.py` |
| manage-service | `python3 -B scripts/review/c04/replay.py` 与 `python3 -B scripts/review/c05/replay.py` |
| kubuddy-frontend | `python3 -B tools/c07/prepare.py ..` 与 `node tools/c07/check.mjs` |
| manage-frontend | `node review/c06/check.mjs` 与 `node review/c08/check.mjs` |
| deploy | `python3 -B scripts/ci/c06/verify.py --workspace ..` 与 `python3 -B scripts/ci/c07/verify.py --workspace ..` |

任何误归属、越权、撤权后仍可见或证据无法核对的情况都应停止试点。继续走各自产品原有的获准路径。上线决定由相应维护者按[组织治理](../../GOVERNANCE.md)记录。
