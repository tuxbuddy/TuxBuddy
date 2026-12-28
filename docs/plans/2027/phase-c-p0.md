# 第三阶段 P0 · 发布证据与支持范围

[年度总议题 #36](https://github.com/tuxbuddy/TuxBuddy/issues/36) · [执行清单](execution.md) · [年度门槛](../../ROADMAP.md#v10-生产级与发布门槛) · [可机读记录](release-evidence.json) · [交付核验 #57](https://github.com/tuxbuddy/deploy/issues/57)

**当前没有可新增分发的组合。** 同一服务二进制在三副本试验中接管了在途任务。整节点停机后，对端读不到独立卷上的文件。还原备份后每组各少一条已确认任务，重试前须核对原任务。两个结果要分开交接。

| 工作 | 可以采取的行动 | 仍受限制的范围 |
| --- | --- | --- |
| [C01 · 进程接管](https://github.com/tuxbuddy/manage-service/pull/170) | 对照任务、尝试、租约代次、回执和独立执行记录复算 | 模拟任务切换收敛。切换时有业务错误，不能承诺无中断或真实主机零残留 |
| [C02 · 整节点和数据恢复](https://github.com/tuxbuddy/deploy/pull/66) | 在空卷恢复文件，先按载荷、时间、身份核对，再决定是否重试 | 共享目录仅为对照。数据库恢复后编号复用。原包按索引下载为 404。[修复](https://github.com/tuxbuddy/manage-service/pull/171)后的独立构建在文件可见时可下载，跨副本分卷和已确认写入丢失仍未解决 |
| [C09 · 本页](https://github.com/tuxbuddy/TuxBuddy/issues/36) | 从每一项的原议题、固定提交及复核命令查证据 | 计数按试验分别登记。源码测试、仿真和已发布二进制的结果不能互换 |
| [C03 · 候选交付](https://github.com/tuxbuddy/deploy/pull/67) | 复核 A10 已验的单机备份与回退路径，按原锁拒绝不一致的导出 | 主线源码全链路复跑通过。两组服务镜像重建仍与原锁不符，高可用与可选联动暂缓 |

[第一阶段](p0-results.md) 的无 AI 单机记录只覆盖 Linux ARM64、Compose 和 SQLite 的受控副本。[第二阶段 P0](phase-b-p0.md) 与 [P1](phase-b-p1.md) 保留独立版本和采样环境。A03 的[分发限制](../../LICENSE-AUDIT.md)继续有效。A09 暂停，B10 无真人结论。跨产品用户绑定、只读跳转和 AI 建议仍待各自评审。未签发组件版本或组织发布决定。

## C09 · 首轮复盘与同日复测

下表按本轮实际测量范围判断。**通过**只覆盖所列动作和条件。**失败**表示已有反例，即使同一项还有未测部分，也保留失败。**缺证据**表示覆盖尚不足。后两种状态都阻塞组织发布。表中分数可以是事件发生数、失败数或通过数，按左侧指标读取。未执行的试验不计作零次成功。

<!-- C09 BEGIN -->

**2026-12-28 UTC · v1.0 暂缓发布。** 1 项通过，6 项失败，5 项缺证据。本次参照组合为 `0.4.3-rc.1`。下次复盘计划为 2027-01-27 UTC。

| 门槛 | 本轮判定 | 责任仓与原议题 | 固定证据 |
| --- | --- | --- | --- |
| [01　千节点容量](#gate-01) | **失败** | [manage-service#118](https://github.com/tuxbuddy/manage-service/issues/118) | [C01](https://github.com/tuxbuddy/manage-service/blob/dd844a17ecb51f2db8b56323d4a0f5fec19f690e/docs/reports/c01/README.md) · [B01](https://github.com/tuxbuddy/manage-service/blob/6ad229212d2270e9b99f62558748c9a9c1132b70/docs/reports/b01/README.md) · [A02](https://github.com/tuxbuddy/deploy/blob/58896d547b145e16489c1433e360a6ddfc3dc32e/releases/candidate.json) |
| [02　十集群只读观测](#gate-02) | **缺证据** | [deploy#34](https://github.com/tuxbuddy/deploy/issues/34) | [B08](https://github.com/tuxbuddy/deploy/blob/41e7f468d8e8cbdc6f24dc4b9830d9755ec82146/scripts/ci/b08/README.md) |
| [03　三副本进程接管](#gate-03) | **通过** | [manage-service#118](https://github.com/tuxbuddy/manage-service/issues/118) | [C01](https://github.com/tuxbuddy/manage-service/blob/dd844a17ecb51f2db8b56323d4a0f5fec19f690e/docs/reports/c01/README.md) |
| [04　Agent 常驻开销](#gate-04) | **失败** | [manage-agent#127](https://github.com/tuxbuddy/manage-agent/issues/127) | [B02](https://github.com/tuxbuddy/manage-agent/blob/8889c3ecba18d3aaa7856e73484a25ff23b50012/docs/reports/b02/README.md) |
| [05　十项遥测正确性](#gate-05) | **缺证据** | [manage-plugins#8](https://github.com/tuxbuddy/manage-plugins/issues/8) | [B03](https://github.com/tuxbuddy/manage-plugins/blob/3efecf99829380c0bbe64104834547e21a778867/docs/b03/README.md) |
| [06　内核与架构兼容](#gate-06) | **缺证据** | [deploy#52](https://github.com/tuxbuddy/deploy/issues/52) | [B03](https://github.com/tuxbuddy/manage-plugins/blob/3efecf99829380c0bbe64104834547e21a778867/docs/b03/README.md) |
| [07　任务终态与残留](#gate-07) | **缺证据** | [manage-service#118](https://github.com/tuxbuddy/manage-service/issues/118) | [C01](https://github.com/tuxbuddy/manage-service/blob/dd844a17ecb51f2db8b56323d4a0f5fec19f690e/docs/reports/c01/README.md) · [B06](https://github.com/tuxbuddy/manage-service/blob/67910eb56229668c740c32ccb01500c9b0f941be/docs/reports/b06/README.md) |
| [08　审批凭证和可回放审计](#gate-08) | **失败** | [manage-service#160](https://github.com/tuxbuddy/manage-service/issues/160) | [B06](https://github.com/tuxbuddy/manage-service/blob/67910eb56229668c740c32ccb01500c9b0f941be/docs/reports/b06/README.md) |
| [09　三十类故障与实际流程](#gate-09) | **缺证据** | [ai-service#20](https://github.com/tuxbuddy/ai-service/issues/20) | [B09](https://github.com/tuxbuddy/ai-service/blob/1e7782c8f8945d5b22fb4625a252670354abf26f/docs/reports/b09/README.md) · [B09a](https://github.com/tuxbuddy/ai-service/blob/1e7782c8f8945d5b22fb4625a252670354abf26f/docs/eval-coverage.md) |
| [10　安全与发布核验](#gate-10) | **失败** | [deploy#57](https://github.com/tuxbuddy/deploy/issues/57) | [C03](https://github.com/tuxbuddy/deploy/blob/cbbc92b001cfb4fd186023356f8e7cf2d3ea8f52/docs/reports/c03/rebuild.md) · [C03a](https://github.com/tuxbuddy/deploy/blob/dd25e0b8cf339b43e563509f29b70c0c384a3f86/docs/panel-readiness.md) · [A03](https://github.com/tuxbuddy/TuxBuddy/blob/deaf52c231ea3beefe8fa454048c92aa3188e7c4/docs/LICENSE-AUDIT.md) · [B06](https://github.com/tuxbuddy/manage-service/blob/67910eb56229668c740c32ccb01500c9b0f941be/docs/reports/b06/README.md) · [SEC](https://github.com/tuxbuddy/TuxBuddy/blob/deaf52c231ea3beefe8fa454048c92aa3188e7c4/docs/SECURITY.md) |
| [11　备份与整节点恢复](#gate-11) | **失败** | [deploy#28](https://github.com/tuxbuddy/deploy/issues/28) | [C02a](https://github.com/tuxbuddy/deploy/blob/5dce13c6c5216cd36dc5fe5227ff0e0158c41dbd/docs/reports/c02/retest/README.md) · [C02](https://github.com/tuxbuddy/deploy/blob/92a838ec6a7333dc970674ae0c231d17fd6b7576/docs/reports/c02/README.md) · [A10](https://github.com/tuxbuddy/deploy/blob/9d68b13ce066ffde423cc7cb905099c12d0db5ee/docs/panel-recovery.md) |
| [12　AI 质量与审批](#gate-12) | **失败** | [ai-service#20](https://github.com/tuxbuddy/ai-service/issues/20) | [B09](https://github.com/tuxbuddy/ai-service/blob/1e7782c8f8945d5b22fb4625a252670354abf26f/docs/reports/b09/README.md) |

## 逐项复核

<a id="gate-01"></a>

### 01　千节点容量 · 失败

Manage 服务 v0.9.0、Redis 7.4.12。Linux ARM64 单机，三副本经 HTTP 入口，MySQL 8.0.46 与 PostgreSQL 16.16 各跑一轮。1,000 个模拟身份，心跳 60 秒，稳态 30 分钟。

- 稳态成功请求各接口 P99 均低于 500 ms 的档位　2/2
- 突发达到同一目标的档位　0/2
- MySQL 稳态业务请求失败　1/825,899
- PostgreSQL 稳态业务请求失败　1/825,899
- MySQL 突发失败　1,218/26,198
- PostgreSQL 突发失败　635/25,490
- 外部积压告警　未测。未接入外部告警接收端，采样队列为空无法替代告警验证。

两档稳态最高成功 P99 分别为 15.476 和 19.881 ms，各有一次切换期指标写入失败。集中突发升至 1,874.983 和 2,150.200 ms。错误未混入成功延迟。

**下一步**　按存活副本均分入口，用独立负载机重测，核对错误、超时、限流、队列和告警送达。

在[进程接管与逐项对账](https://github.com/tuxbuddy/manage-service/blob/dd844a17ecb51f2db8b56323d4a0f5fec19f690e/docs/reports/c01/README.md)所在仓库对应提交复核　`python3 -B scripts/e2e/c01/verify.py`

<a id="gate-02"></a>

### 02　十集群只读观测 · 缺证据

KuBuddy 0.6.2、Go SDK v0.10.1。Linux AMD64，两套 kind，合成主机映射。

- 已覆盖集群与目标数　2/10
- 授权样本命中　9/9
- 跨登记及撤权拒绝　2/2
- 观察身份写请求　0/166
- Pod 到主机内核的完整关联　未测。未接通 Manage 历史授权与现场数据链，也未扩至十集群。

同名、重建和迟到样本在受限 SDK 范围内通过。准备环境的写入另计。

**下一步**　先补只读采集器的十集群实测和真实主机归属，保留缺失及撤权反例。

在[双集群逐例真值](https://github.com/tuxbuddy/deploy/blob/41e7f468d8e8cbdc6f24dc4b9830d9755ec82146/scripts/ci/b08/README.md)所在仓库对应提交复核　`python3 -B scripts/ci/b08/verify.py scripts/ci/b08/sample.json`

<a id="gate-03"></a>

### 03　三副本进程接管 · 通过

Manage 服务 v0.9.0、Redis 7.4.12。Linux ARM64 单机，三副本经 HTTP 入口，MySQL 8.0.46 与 PostgreSQL 16.16 各跑一轮。停止调度租约持有者，独立追加模拟执行日志。

- MySQL 在途目标对账　151/151
- PostgreSQL 在途目标对账　151/151
- MySQL 丢失或重复的模拟执行　0/11,102
- PostgreSQL 丢失或重复的模拟执行　0/11,102
- 未决重试被拒绝　2/2

仅在模拟 config_fetch 范围通过。两档各 149 个待发、2 个已发。调度租约代次由 1 到 2，接管区间为 77.659–78.985 和 74.226–75.534 秒。拒绝重试的审计 ID 为 3350、3335。

**下一步**　扩大范围前在真实执行器复核隔离令牌与迟到执行。客户端中断另见 01，整节点与卷故障见 11。

在[进程接管与逐项对账](https://github.com/tuxbuddy/manage-service/blob/dd844a17ecb51f2db8b56323d4a0f5fec19f690e/docs/reports/c01/README.md)所在仓库对应提交复核　`python3 -B scripts/e2e/c01/verify.py`

<a id="gate-04"></a>

### 04　Agent 常驻开销 · 失败

宿主 3fd5fa4、插件 v0.2.0、服务 v0.9.0。Ubuntu 24.04 ARM64，三个 cgroup，单跳合成中继。复跑 587 个采样点。

- RSS 峰值不超过 50 MiB 的预算档　7/7
- 单核 CPU 五分钟均值不超过 1% 的预算档　4/7
- 合成事件入库　474/704
- 合成指标确认　154/380
- 完整内核开销　未测。可选安全插件内层关闭，未覆盖活跃探针和 BPF Map。

活跃中继、满载、恢复分别为 1.1299%、1.3095%、1.2898%。各阶段口径见原报告，队列排空后仍有数据缺失。

**下一步**　调低并发与补发速率，量化缓存淘汰，再用同一构建跑原生长稳。

在[进程树与曲线](https://github.com/tuxbuddy/manage-agent/blob/8889c3ecba18d3aaa7856e73484a25ff23b50012/docs/reports/b02/README.md)所在仓库对应提交复核　`python3 -B scripts/e2e/agent-budget/report.py docs/reports/b02/repeat --verify`

<a id="gate-05"></a>

### 05　十项遥测正确性 · 缺证据

manage-plugins f4f5bb3、deploy 804279f。QEMU TCG，AMD64 Debian 10/11 与 Ubuntu 24.04、ARM64 Ubuntu 24.04。

- 来宾场景通过　27/32
- 能力不足跳过　5/32
- 块 IO 配对通过的来宾　3/4
- 主缺页通过的来宾　4/4
- 中断配对通过的来宾　3/4
- 十项判据同档全部通过　未测。4.19 跳过块 IO 和中断等场景，部分判据只有组件测试或另一组 kind 记录。

四档中的 32 个场景与组织的十项判据分母不同。4.19 的缺测不能计入通过。

**下一步**　按每项判据补真实内核对照，复查请求碰撞、事件丢失和降级标记。

在[来宾内核及十项判据](https://github.com/tuxbuddy/manage-plugins/blob/3efecf99829380c0bbe64104834547e21a778867/docs/b03/README.md)所在仓库对应提交复核　`python3 -B docs/b03/check.py`

<a id="gate-06"></a>

### 06　内核与架构兼容 · 缺证据

manage-plugins f4f5bb3、deploy 804279f。QEMU TCG，AMD64 Debian 10/11 与 Ubuntu 24.04、ARM64 Ubuntu 24.04，来宾内核 4.19、5.10 和 6.8。

- 完整执行八个场景的来宾　3/4
- 卸载后程序和 Map 回到基线的已测档　3/3
- 目标发行版和架构完整覆盖　未测。4.19 未记录卸载前后对照。缺 RHEL 系、国产 Linux 和原生 ARM64 的同条件实测。

ARM64 仿真的传感器单核 CPU 均值含恢复期为 9.22%。仅凭仿真不能归因于原生硬件。

**下一步**　以部署仓为主，在插件仓复核原始记录。补齐发行版与架构组合、卸载、降级和禁止误报的样例。

在[来宾内核及十项判据](https://github.com/tuxbuddy/manage-plugins/blob/3efecf99829380c0bbe64104834547e21a778867/docs/b03/README.md)所在仓库对应提交复核　`python3 -B docs/b03/check.py`

<a id="gate-07"></a>

### 07　任务终态与残留 · 缺证据

Manage 服务 v0.9.0、Redis 7.4.12。Linux ARM64 单机，三副本经 HTTP 入口，MySQL 8.0.46 与 PostgreSQL 16.16 各跑一轮。模拟执行失败、回执超时和迟到。

- 未决状态重试返回 409　2/2
- 迟到回执对账为成功　2/2
- 已失败后新尝试单次执行　2/2
- 真实命令或探针残留　未测。未在真实节点断链、卸载和重连，模拟器没有主机副作用可清点。

控制任务从 unknown 对账到 success。显式对账留有请求和响应码，语义动作列为空。

**下一步**　隔离主机上补断链、超时和切换的执行前后清点，核对任务、尝试、令牌与审计。

在[进程接管与逐项对账](https://github.com/tuxbuddy/manage-service/blob/dd844a17ecb51f2db8b56323d4a0f5fec19f690e/docs/reports/c01/README.md)所在仓库对应提交复核　`python3 -B scripts/e2e/c01/verify.py`

<a id="gate-08"></a>

### 08　审批凭证和可回放审计 · 失败

服务 v0.9.0、主线 e09a880、宿主 3fd5fa4。Darwin ARM64，Go 1.27.5，合成数据与路由清点。

- 建议逐次审批的动作中强制一次性凭证　1/20
- 强制独立双人复核的动作　0/20
- 真实执行的凭证及审计覆盖　未测。没有生产执行样本。分母 20 是建议的动作类别，未统计线上次数。

高危网络诊断已有绑定目标与参数的一次性凭证。其余 19 类未证实具备同等约束。双人复核单列，通用用户标准仍待评审。

**下一步**　核准动作分母，逐项回放拒绝、参数变化、消费、回执与操作者。同一人的多个账号不能充当独立审批人。

在[动作矩阵与回放](https://github.com/tuxbuddy/manage-service/blob/67910eb56229668c740c32ccb01500c9b0f941be/docs/reports/b06/README.md)所在仓库对应提交复核　`bash scripts/e2e/approval.sh`

<a id="gate-09"></a>

### 09　三十类故障与实际流程 · 缺证据

ai-service 0ef0bc7、Qwen3-4B Q4_K_M、blind/observations-v3，按 v4 重评。Darwin ARM64，Apple M5 Metal，本地合成观测，单并发。

- 离线夹具通过的机制　30/30
- 离线夹具样本　50/50
- 本地真实模型覆盖的机制　3/30
- 三类中有完整八阶段同次记录　0/3
- 真实处置链路的成功率　未测。本次无真实八阶段运行。覆盖记录为零不等于执行后全部失败。

CPU 节流、OOM、NFS 写延迟共 12 题。离线、模型和真实故障处置三组独立计量。

**下一步**　从三类故障起，用同一编号跟踪发现、定位、采集、分析、规划、审批、执行和验证，再扩至 30 类。

在[模型盲测与重评分](https://github.com/tuxbuddy/ai-service/blob/1e7782c8f8945d5b22fb4625a252670354abf26f/docs/reports/b09/README.md)所在仓库对应提交复核　`go test -count=1 ./internal/diag/eval -run '^TestB09'`

<a id="gate-10"></a>

### 10　安全与发布核验 · 失败

历史 0.4.2-replay.1 与候选 0.4.3-rc.1，服务 v0.4.2 与 v0.9.0。Linux ARM64，公开附件，BuildKit 0.34.2，隔离回放与组织分发登记。

- 源码与模块归档相符　11/11
- 重取附件摘要相符　8/8
- 控制台配置摘要相符　2/2
- 服务镜像配置符合原锁　0/2
- 全量发布和权限负例　未测。缺同一交付物的完整签名、SBOM、权限矩阵、越权、重放和参数变更拒绝审计。

原打包工具拒绝服务镜像。诊断性导出在两台机器重复得到相同的新摘要，均与原锁不同。A03 限制继续适用。 主线依赖变更后，源码构建、安装、升级样例、备份和恢复通过。此轮 CI 未使用两个历史锁定的服务镜像。

**下一步**　由组织和交付维护者共同复核新候选。保留原锁，补签名、SBOM、全量权限和安全检查，先消除 P0 阻塞。

在[锁与镜像复核](https://github.com/tuxbuddy/deploy/blob/cbbc92b001cfb4fd186023356f8e7cf2d3ea8f52/docs/reports/c03/rebuild.md)所在仓库对应提交复核　`python3 -B docs/reports/c03/check.py`

<a id="gate-11"></a>

### 11　备份与整节点恢复 · 失败

服务 v0.9.0、PostgreSQL 16.16、Redis 7.4.12，另列 A10 SQLite。复测程序为 v0.9.0 源码叠加服务 #171 两个文件，未发布。Linux ARM64，每轮两套四工作节点 kind，对比独立 RWO 卷和共用宿主目录。

- 原包 · 写入节点停机后，对端独立卷直接可读　0/5
- 原包 · 恢复至空卷后可读　5/5
- 原包 · 共享对照直接可读　5/5
- 原包 · 独立卷按发布索引取包成功时点　0/5
- 原包 · 共享对照按索引取包成功时点　0/5
- 原包 · 独立卷恢复已确认任务　2/3
- 原包 · 共享对照恢复已确认任务　2/3
- 修复复测 · 独立卷按索引下载并核对摘要的成功时点　3/5
- 修复复测 · 独立卷在原写入节点停机后直接可读　0/5
- 修复复测 · 独立卷恢复已确认任务　2/3
- 修复复测 · 共用目录按索引下载并核对摘要的成功时点　5/5
- 修复复测 · 共用目录在原写入节点停机后直接可读　5/5
- 修复复测 · 共用目录恢复已确认任务　2/3
- 最坏数据丢失窗口　未测。只演练两个备份点，缺连续归档、故障边界及备份后文件写入样本。

原包节点恢复至稳定流量为 51.018 和 41.547 秒，数据库与冷缓存为 32.754 和 30.350 秒。两组各丢一条备份后确认的任务并复用编号。快照到故障为 8.362–8.819 秒，短于本次 60 秒间隔。按索引取包仍为 404，端到端恢复失败。 修复后独立卷在写入端和两次恢复后可读，对端在恢复前两次仍为 404。共用目录五个时点均可读。两组冷恢复仍各丢一条并复用编号。

**下一步**　保留旧候选失败判定。新候选重新发布索引并核对安装。按业务内容核对编号复用，补生产同构存储、备份周期边界和文件完整性。

在[上传索引修复后重跑两种卷布局](https://github.com/tuxbuddy/deploy/blob/5dce13c6c5216cd36dc5fe5227ff0e0158c41dbd/docs/reports/c02/retest/README.md)所在仓库对应提交复核　`python3 -B scripts/ci/c02/verify.py`

<a id="gate-12"></a>

### 12　AI 质量与审批 · 失败

ai-service 0ef0bc7、Qwen3-4B Q4_K_M、blind/observations-v3，按 v4 重评。Darwin ARM64，Apple M5 Metal，本地合成观测，单并发。

- 模型回答符合盲测判据　2/12
- 正例明确根因命中　0/3
- 应拒答时正确拒答　0/6
- 引用的读数有效　35/50
- 结论合格且带有效引用　9/12
- 高危动作审批覆盖　未测。没有派发高危动作。分母为零，不计算比例。

50 次引用都找得到 ID，其中 15 次使用过期观测。有效追溯未达到 100%。根因命中目标仍待评审。

**下一步**　维持人工诊断。让独立人员复核标签与证据方向，先评审阈值，再补真实执行和审批记录。

在[模型盲测与重评分](https://github.com/tuxbuddy/ai-service/blob/1e7782c8f8945d5b22fb4625a252670354abf26f/docs/reports/b09/README.md)所在仓库对应提交复核　`go test -count=1 ./internal/diag/eval -run '^TestB09'`

<!-- C09 END -->

## 下一次如何复盘

1. 按[首轮基线](evidence.md)和年度判据向责任仓收取同一候选的版本、拓扑、原始计数、失败及复跑步骤。在每项首份报告的固定提交执行所列命令。归档复算只能检查留存记录。要重新测量，使用报告指定的隔离环境和输入。
2. 在 [release-evidence.json](release-evidence.json) 更新快照。`all` 要求分子等于分母，`zero` 要求分子为零，`observe` 仅列观测值，`missing` 需要两个空值和具体原因。变化的样本不能拼接成同一个比率。旧结果由 Git 提交保留。
3. 从组织仓根目录运行下列检查。CI 校验记录结构、比例与表格，不访问私有运行环境或代替维护者判断证据是否充分。所有门槛通过后仍须另行组织评审。
4. 每 30 天在 [#36](https://github.com/tuxbuddy/TuxBuddy/issues/36) 记录变更和未过项，交给 [deploy#57](https://github.com/tuxbuddy/deploy/issues/57) 逐档复核。下次日期是计划，尚未开展该次复盘。

```sh
python3 -B scripts/release_evidence.py --write
python3 -B scripts/release_evidence.py
python3 -B scripts/test_release_evidence.py
python3 -B scripts/check-docs.py
```
