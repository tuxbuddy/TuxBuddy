# 第二阶段 P1 验收记录

[整体规划](README.md) · [执行清单](execution.md) · [第二阶段 P0](phase-b-p0.md) · [发布门槛](evidence.md) · [组织总议题 #36](https://github.com/tuxbuddy/TuxBuddy/issues/36)

**2026-12-28 UTC。六项 P1 中，五项已完成本阶段要求的抽查、评审或校准。B10 已交付工具，真人复测未开始。** 本轮可以复用双集群对账方法和三类模型样本。原生 ARM64 预算、十集群覆盖、线上授权和真人试用仍缺证据。跨产品只读关联和 AI 建议均维持关闭。

## 从验收结果查证据

| 工作与结论 | 已交付的证据 | 原议题及保留项 |
| --- | --- | --- |
| B03　四个 Linux 来宾，27/32 场景通过，5 个跳过 | [十项索引、三条曲线和复核命令](https://github.com/tuxbuddy/manage-plugins/blob/3efecf99829380c0bbe64104834547e21a778867/docs/b03/README.md) · [插件 PR #13](https://github.com/tuxbuddy/manage-plugins/pull/13) | [插件 #8](https://github.com/tuxbuddy/manage-plugins/issues/8) 完成，[部署 #52](https://github.com/tuxbuddy/deploy/issues/52) 保留安全分档 |
| B04　单条告警的正例和五组反例已评审，暂缓接入 | [输入、回答和拒答](https://github.com/tuxbuddy/ai-service/blob/0ef0bc762089172b0db63169f8b32a9b14fbcded/docs/alert-advice-review.md) · [AI PR #56](https://github.com/tuxbuddy/ai-service/pull/56) · [组织 PR #61](https://github.com/tuxbuddy/TuxBuddy/pull/61) | [AI #50](https://github.com/tuxbuddy/ai-service/issues/50) 完成，[组织 #37](https://github.com/tuxbuddy/TuxBuddy/issues/37) 保留 L2 决策 |
| B07　两个项目验证授权、过期、迁移和停用 | [逐机真值与四项回归](https://github.com/tuxbuddy/ark/blob/348ea568cc42c3a78dd3179596b466a03dad082e/docs/b07-ownership-quality.md) · [Ark PR #8](https://github.com/tuxbuddy/ark/pull/8) · [组织 PR #62](https://github.com/tuxbuddy/TuxBuddy/pull/62) | [Ark #5](https://github.com/tuxbuddy/ark/issues/5) 完成，[组织 #38](https://github.com/tuxbuddy/TuxBuddy/issues/38) 保留 L2 与工具验收 |
| B08　双集群同名对象命中 9/9，错绑、漏采和越权均为零 | [逐例真值与清理步骤](https://github.com/tuxbuddy/deploy/blob/41e7f468d8e8cbdc6f24dc4b9830d9755ec82146/scripts/ci/b08/README.md) · [Go SDK PR #26](https://github.com/tuxbuddy/kubuddy-sdk/pull/26) · [部署 PR #65](https://github.com/tuxbuddy/deploy/pull/65) | [SDK #21](https://github.com/tuxbuddy/kubuddy-sdk/issues/21) 完成，[部署 #34](https://github.com/tuxbuddy/deploy/issues/34) 保留十集群和 C07 |
| B09　三类机制，脚本回放 12/12，真实模型 2/12 | [盲测结果、原答和重评分](https://github.com/tuxbuddy/ai-service/blob/1e7782c8f8945d5b22fb4625a252670354abf26f/docs/reports/b09/README.md) · [AI PR #57](https://github.com/tuxbuddy/ai-service/pull/57) | [AI #20](https://github.com/tuxbuddy/ai-service/issues/20) 保留全量验收 |
| B10　两轮试用的记录和比较工具已就绪，目标 4/5 未测 | [同难度对照、统计和清理](https://github.com/tuxbuddy/manage-frontend/blob/90ba3dd88d83931c6733a041d830519fdbe626b5/scripts/first-diagnosis/B10.md) · [前端 PR #43](https://github.com/tuxbuddy/manage-frontend/pull/43) | [前端 #40](https://github.com/tuxbuddy/manage-frontend/issues/40) 等待首轮和另一组首次使用者 |

## 跨仓使用条件

### 内核观测与资源归属

1. **门槛 5、6**　在固定的插件 f4f5bb3 和部署脚本 804279f 上，用 QEMU TCG 对照块 IO、主缺页和中断。4.19 的五个跳过项和卸载计数缺失单列。5.10 AMD64、6.8 AMD64、6.8 ARM64 三档卸载后程序与 Map 数量回到基线。含恢复期的传感器单核 CPU 均值依次为 0.84%、0.99% 和 9.22%。仅第二档按预算硬判。ARM64 仿真的稳定段仍为 3.51%，需要在原生硬件复核。完整进程树开销另见 [B02](phase-b-p0.md)。
2. **门槛 2**　[两套临时 kind](https://github.com/tuxbuddy/deploy/actions/runs/52257607039/job/161603410244) 分别登记在同一 KuBuddy 0.6.2 实例。Go SDK v0.10.1 查询与直接读取的控制者 UID、Pod UID、节点容器和采样区间一致。原地重建、跨节点调度、短生命周期、根重建及重新启用均命中。跨登记和撤权两次拒绝，没有输出对象。观察身份 166 次读、0 写，操作员的准备写入另计。A 的一次脉冲增加 41 个节流周期，B 的前后对照均为 0。
3. **继续限制**　主机映射由测试台分配。旧记录延后 17.57 秒送入本地比较器，仅匹配旧对象。禁用 CRI 后 18 次均未解析。没有验证现场消息队列、历史授权、跨产品跳转、浏览器或十集群。另有 [Agent 的独立 kind 联调](https://github.com/tuxbuddy/manage-agent/actions/runs/52257520674)。按 [#47](https://github.com/tuxbuddy/TuxBuddy/issues/47) 维持试点关闭。
4. **部署仓合并状态**　[独立校验](https://github.com/tuxbuddy/deploy/runs/161608631326)通过。两档脚本兼容检查和依赖 Zeus SDK v0.2.0 的全链路构建未通过，[同一基线](https://github.com/tuxbuddy/deploy/actions/runs/52238599601)也有这三项失败。部署 PR 按提交提供证据，尚未合入主线。

### 告警建议与授权

- [RFC-0002](../../RFCs/RFC-0002-manage-ark.md) 的项目 1 绑定冲突由 1/5 变为 0/4。一次同步后未归属为 2/4，人工确认后为 0/4。迁移改变分母，不能推算生产改善率。两个项目短周期超时时分别有 5/5 和 1/1 过期，不能归入未归属。迁移期间旧详情不可见，新项目没有继承旧应用和负责人。停用期间无新增请求，复用前重新核验当前授权。
- [RFC-0006](../../RFCs/RFC-0006-alert-advice.md) 规定先预览单条告警的最小证据。过期、跨项目、迁移、重试及超时分别检查。模型只给待核对建议。人工采纳、执行、后窗改善和人工关闭分别留痕。没有可比窗口时保留无法判定。
- **门槛 9、12**　Qwen3-4B Q4_K_M 本机盲测以 12 条合成样本逐题计分。CPU 节流、OOM、NFS 写延迟分别为 0/4、1/4、1/4。明确根因命中 0/3，合理拒答 0/6，合理存疑 2/3。50 次引用都能在本题快照找到，35 次有有效读数，15 次错误使用过期证据。合格且有引用的结论为 9/12。v3 将“未触发 OOM”误计为命中，v4 用同一批原答重评，负例误报 1/9 → 0/9，总分未变。三条反证均含无依据的判断。此前 CPU 推理中断的 2 个失败和 10 个未发送样本另列。没有在真实环境验证八阶段完整流程或高危动作审批，不能据此确定发布阈值。
- **试点前**　仍需确认授权边界、证据留存、幂等、历史复核与模型阈值。两份 RFC 保持 Review。[服务端关联 #161](https://github.com/tuxbuddy/manage-service/issues/161) 和 [控制台核对 #41](https://github.com/tuxbuddy/manage-frontend/issues/41) 保留验收条件，未进入在线试点。

### 首次体验

A09 暂停。观察工具的 11 项本地测试和多版本 Node.js 检查只验证工具。首轮须有五名同意匿名记录的首次使用者，保留中断和退出。按实际误读完成改进后，再用另一组五名新手、同难度任务及相同计时规则复测。独立找到有效证据要求三个打点最晚在 600 秒内完成，在此之前和当时均未求助。另核对未改善、缺测和人工关闭。当前没有两轮完成率、节时或误读变化可报告。
