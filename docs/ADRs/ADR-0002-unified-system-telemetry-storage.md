# ADR-0002：系统遥测存储采用「关系库 + ClickHouse 双写分层」与「先合桶再算分位」的唯一口径

- 状态：Accepted（2026-12-14 组织级 L3 评审过审，评审记录与整改清单见 [tuxbuddy/TuxBuddy#27](https://github.com/tuxbuddy/TuxBuddy/issues/27)；manage-service 实现已按本 ADR 的口径运行）
- 日期：2026-12-14
- 决策层级：L3（组织级）
- 关联：[tuxbuddy/TuxBuddy#12](https://github.com/tuxbuddy/TuxBuddy/issues/12)、[tuxbuddy/TuxBuddy#27](https://github.com/tuxbuddy/TuxBuddy/issues/27)（L3 评审记录）、[manage-service#42](https://github.com/tuxbuddy/manage-service/issues/42)、[manage-service#78](https://github.com/tuxbuddy/manage-service/issues/78)（评审整改单）、[manage-service/docs/TELEMETRY_STORAGE.md](https://github.com/tuxbuddy/manage-service/blob/main/docs/TELEMETRY_STORAGE.md)

## 背景

TuxBuddy 的产品定位已收敛为「AI-Native Linux 系统可观测与故障诊断生态」（[TuxBuddy#8](https://github.com/tuxbuddy/TuxBuddy/issues/8)），Kubernetes 只做系统观测场景。系统观测平台的难点不只是写探针，而是**后续数据管道的容量控制**：按默认参数估算，1000 节点每天约产生 **11.52 亿个样本**。

在此之前，组织层没有遥测存储设计文档——schema、TTL、降采样、分位口径、高基数控制、资源关联各项散落在实现与配置里，无人能在改动前判断影响面，也无法回答「集群 P99 到底怎么算」。

三个必须一次性定死的问题：

1. **分层**：高频内核遥测若全落关系库，生产不可运维；
2. **分位口径**：P99 若对各节点 P99 取平均，结果无物理意义且系统性低估长尾；
3. **容量**：无 TTL / 无 rollup 的只增不减存储，1000 节点规模下必然失控。

## 备选方案

| 方案 | 优点 | 代价 |
|---|---|---|
| A. 双写分层 + 单一口径（关系库保近期、ClickHouse 保长期；先合桶再算分位） | 近期查询不依赖 ClickHouse 可用性；分位口径唯一且可验证；扩容路径清晰 | 两套存储运维成本；需处理 TTL/rollup 一致性 |
| B. 全部落 ClickHouse | 单存储、扩展性好 | ClickHouse 不可用时主链路降级；小规模部署过重；资产类数据不适合 |
| C. 全部落关系库 | 实现最简单 | 高频内核遥测写入放大与膨胀不可控；无法支撑 1000 节点 |
| D. 节点侧预聚合后上报 | 控制面数据量小 | 多节点口径分裂、桶边界不一致即错并；节点算力成本转移给被观测主机 |

## 决策

1. **采用方案 A：关系库 + ClickHouse 双写分层。**
   - 关系库（PG/SQLite/MySQL）：主机资产、配置、用户、任务、直方图摘要与逐桶（近期）、内核事件（近期）、诊断结论、审计；
   - ClickHouse：eBPF 延迟直方图、进程级 Top-K、内核异常事件（长期分析面）、系统基础指标；
   - 文件 / 对象存储：Profiling 制品（火焰图、调用栈、大型诊断包）。
2. **分位口径唯一：先合桶再算分位。** 跨节点聚合必须按 `le` 合并累计桶后在合并桶上取分位；**禁止**对各节点 P99 取平均。目标序 `ceil(total × q)`，取累计计数达到目标的第一个桶上界，与节点侧 `HistogramSummaryOf` 同口径。
3. **保留周期同源可配。** 关系库 TTL 由 `bpf_telemetry.retention_hours`（缺省 720 小时 = 30 天）驱动，每小时分批清理；**ClickHouse 镜像必须使用同源同参的 TTL**，不得另立口径。
4. **`observed_at` 与 `ingested_at` 严格分离**，前者是内核/节点发生时间（补发不覆盖），后者是入库时间。
5. **质量四态不可伪装**：`valid` / `stale` / `unsupported` / `error`，非 `valid` 必须带 `reason`；能力不可用时不得以 0 或缺省值冒充。
6. **降采样集中在控制面。** 节点侧不做降采样决策；存储层 rollup（1m/5m/1h）与原始层**桶边界必须一致**，查询响应须标注数据粒度。
7. **幂等由内容指纹保证。** 事件与直方图批次的 `event_id` 按内容指纹计算并加唯一索引，agent 重试与 spool 补发不产生重复行，亦不产生重复告警。
8. **设计文档随实现演进。** 完整 schema / TTL / 降采样 / 合并口径 / 时间对齐 / 高基数控制 / 资源关联见 manage-service 仓 `docs/TELEMETRY_STORAGE.md`；实现与文档不一致时，以**修正文档或修正实现并同步**为准，不允许文档声称与实现脱节。

## 后果

- 正面：集群级分位口径唯一且可判真；容量有明确分层与 TTL 路径；1000 节点压测有可对照的设计依据；跨仓（agent 桶边界、control 合并、monitor 侧展示）有一份共同口径文档。
- 负面 / 义务：需长期维护两套存储的清理与观测（ClickHouse TTL 缺口 G1 **已闭合**，manage-service#43）；存储层 rollup 缺口 G2 **已闭合**（manage-service#44，1m/5m/1h 三层 + 按窗口选层 + 响应标注数据粒度）；合并口径缺口 G3（桶边界校验）与 G4（分母/截断口径、判别性用例）**已闭合**（manage-service#45 / #46，commit 39a2f41）——稀疏尾桶按样本结转后合并，桶集合与上报总量不自洽时显式拒绝合并，分布与分母同源。**已闭合**：G5 的 **Top-K 侧**——进程级 Top-K 指标序列已有采集面（manage-agent `/proc` 只读 Top-N 采集，commit `b4a2ba6` 按契约经 `POST /agents/:id/topk` 上报）、存储面与查询面（manage-service `d959b87`：`internal/app/toptelemetry` 摄取 K=10 / 维度与序列闸门 / `GET /projects/:id/metrics/topk` 查询），[manage-service#54](https://github.com/tuxbuddy/manage-service/issues/54) 已关闭；跨仓契约规范见 [docs/specs/process-topk-contract.md](../specs/process-topk-contract.md)。**已闭合**：G1 / G2 已**经真实环境验证**（manage-service#49 真实 ClickHouse 24.8：镜像表 TTL 与主动 purge 四项行为断言全过，验证中暴露并修掉两处镜像面静默失效——TTL 表达式被 CH 拒绝导致镜像表建不出来、purge 时间戳未加引号导致清理一直失败；manage-service#52 真实 MySQL 8.0：各层行数与容量模型逐项吻合、原始层与 rollup 层分位完全一致）；**G5 的 **Profiling 制品侧**（manage-service#53，commit 291d6c4：节点侧制品带过期时刻 + 保留期清理器 + CAS 引用计数回收 + 孤儿上传会话清理）与 **G6**（诊断结论 180 天保留——ai-service 以保留期下限 180 天 + 周期清理器实现，无需独立保留策略；⚠️ 原指针 ai-service#8 / #9 指向的是「诊断结论结构化 / 故障集评测」主题，与 180 天保留无关，已更正为 [ai-service#7](https://github.com/tuxbuddy/ai-service/issues/7)）。
- 边界：设计文档 **Approved 前**，本文与 manage-service 实现存在口径漂移的可能；组织级评审须确认 §决策 3 与 §决策 6 的落地优先级。落地事实：**§决策 3（ClickHouse TTL）已于 2026-12-14 由 [manage-service#43](https://github.com/tuxbuddy/manage-service/issues/43) 落地、§决策 6（存储层 rollup）由 [#44](https://github.com/tuxbuddy/manage-service/issues/44) 落地**，两者的口径已在 manage-service `docs/TELEMETRY_STORAGE.md` §2.4 / §2.3 / §3 / §4 回写；**实现落地不等于本文获批**（G5 两侧实现均已落地：制品侧 [#53](https://github.com/tuxbuddy/manage-service/issues/53)、Top-K 侧 [#54](https://github.com/tuxbuddy/manage-service/issues/54) 已关闭）。

## 评审待确认项

1. ClickHouse TTL 与 rollup 的优先级是否与 v0.2「内核观测基础」阶段同批交付（**实施事实：二者已于 2026-12-14 同批落地**——manage-service#43 / #44，并于同日**经真实环境验证**（ClickHouse 24.8 + MySQL 8.0：manage-service#49 / #52）；本文仍待 L3 评审，落地不替代评审）；
2. 进程级 Top-K 与 Profiling 制品的具体存储归属（G5）——**实施事实：制品侧已落定并落地**（manage-service#53，commit 291d6c4；口径见 manage-service `docs/TELEMETRY_STORAGE.md` §1 / §2.5 / §3 / §7），**Top-K 侧存储归属与实现均已落地**（manage-service#54 已关闭：控制面 `d959b87` + 节点侧 manage-agent `b4a2ba6`，契约规范 [docs/specs/process-topk-contract.md](../specs/process-topk-contract.md)）；
3. 诊断结论 180 天保留是否需要独立保留策略（G6）——**实施事实：不需要**；ai-service 以保留期下限 180 天（`internal/app/incident/incident.go` `MinRetentionDays`）+ 周期清理器（`internal/app/incident/store.go`、`cmd/server/bootstrap/routes.go`）落实；诊断结果引用制品的下载保障窗口由制品侧引用保护兜底（manage-service#53）；
4. **§决策 1 的分层归属与实现不一致（2026-12-14 L3 评审发现）→ 已定案并落地：路径 A（补实现）**——组织决定**补实现**而非改口径：
   - **Top-K 随指标面选层进 CH**：`metric.Service` 抽 `InsertSamples` / `QuerySamples`（与 `Ingest` / `Query` 同一存储分支），`toptelemetry` 的落库、查询、清理三处全部改走它；真实 ClickHouse 24.8 用例 `TestTopKIngestAndQueryThroughClickHouse` 背书（关系库 0 行 = 选层非双写 + 镜像面可查 + TopK 结果一致）；
   - **「双写」按数据类写死进设计文档**：`manage-service/docs/TELEMETRY_STORAGE.md` §1 分层原则 4 改为两型——bpf 面（直方图 / 内核事件）双写、指标面（系统基础指标 / 进程级 Top-K）选层，两者不同时写；
   - 本文 §决策 1 的「ClickHouse：进程级 Top-K」自路径 A 起与实现一致；`audit` 仍只落关系库（§1 已按事实标注，不在本项范围）。

   跟踪：[manage-service#78](https://github.com/tuxbuddy/manage-service/issues/78)、[TuxBuddy#27](https://github.com/tuxbuddy/TuxBuddy/issues/27)。

## 变更历史

- 2026-12-14：创建（Proposed），依据 manage-service 实现的实证核对（2026-12-14）起草。
- 2026-12-14：缺口状态回填——G1（ClickHouse TTL）随 manage-service#43 闭合、G2（存储层 rollup）随 manage-service#44 闭合；G3 / G4 仍开。本文状态仍为 **Proposed**，未获组织级 L3 评审。
- 2026-12-14：缺口状态再回填——G3（桶边界校验）与 G4（分母/截断口径 + 判别性用例）随 manage-service#45 / #46 闭合（合并改为逐样本结转，分布与分母同源，不自洽输入显式拒绝合并）；G5 落单 manage-service#53。本文状态仍为 **Proposed**，未获组织级 L3 评审。
- 2026-12-14：缺口状态三回填——G5 的 Profiling 制品侧随 manage-service#53 闭合（commit 291d6c4：节点侧制品带过期时刻、保留期清理器、CAS 引用计数回收、孤儿上传会话清理），Top-K 侧实现面转 manage-service#54；G6 确认已实现（ai-service 保留期下限 180 天 + 清理器已接线）并更正跟踪指针为 ai-service#7（原 #8 / #9 指向无关主题）。本文状态仍为 **Proposed**，未获组织级 L3 评审。
- 2026-12-14：缺口状态四回填——G1 / G2 补记**真实环境验证**（manage-service#49 真实 ClickHouse 24.8、manage-service#52 真实 MySQL 8.0）：验证中暴露并修掉 ClickHouse 镜像面两处静默失效（TTL 表达式被 CH 拒绝 ⇒ 镜像表建不出来；purge 时间戳未加引号 ⇒ 主动清理一直失败），修法与用例见 commit 4eec8a9 / 672cf1f。本文状态仍为 **Proposed**，未获组织级 L3 评审。
- 2026-12-14：缺口状态五回填——**G5 的 Top-K 侧闭合**（manage-service#54 已关闭）：控制面 `d959b87` 落地上报契约 `POST /agents/:id/topk`、摄取闸门（K=10 / 单快照 200 / 维度白名单 / 序列 1000·20000）与查询面 `GET /projects/:id/metrics/topk`；节点侧 manage-agent `b4a2ba6` 把 `/proc` Top-K 采集对齐该契约（`topk.process.cpu_pct` / `topk.process.rss_kb`，此前发的 `process_top_*` 走普通指标面、进不了 Top-K 查询面，属跨仓契约不一致，已修）；契约规范落 [docs/specs/process-topk-contract.md](../specs/process-topk-contract.md)。本文状态仍为 **Proposed**，未获组织级 L3 评审。
- 2026-12-14：**首轮 L3 组织级评审**（记录 [TuxBuddy#27](https://github.com/tuxbuddy/TuxBuddy/issues/27)）——结论 **暂不过审**。逐条取证：D3 / D4 / D6 / D7 落地；D2 主体落地但目标序两处写法不一致（控制面 `+0.9999999999` vs 节点侧 `math.Ceil`）；D5 只在采集面强制、`unsupported/error` 在控制面链路无生产者；**D1 与实现不一致**（指标面 CH 启用时是选层非双写、进程级 Top-K 无任何 CH 路径，与「ClickHouse：进程级 Top-K」相反）⇒ 新增 §评审待确认项 4 待组织二选一；D8 有两条文档失实（已随评审更正为 manage-service §9 G7）。整改跟踪 [manage-service#78](https://github.com/tuxbuddy/manage-service/issues/78)；复审判据见评审单 §五。本文状态仍为 **Proposed**，未获组织级 L3 评审。
- 2026-12-14：**路径 A 定案并落地**（组织决定，回应 §评审待确认项 4）——Top-K 的落库 / 查询 / 清理改走指标面**选层**存储（`metric.Service` 的 `InsertSamples` / `QuerySamples` / `PurgeBefore`，与 `Ingest`/`Query` 同一存储分支，manage-service `ac96704`），真实 ClickHouse 24.8 用例 `TestTopKIngestAndQueryThroughClickHouse` 背书（关系库 0 行 ⇒ 选层非双写、镜像面可查、TopK 结果一致）；「双写 vs 选层」按数据类写进设计文档 §1 分层原则 4（`d6494bc`），§9 G7 闭合。同批：D2 目标序抽成 `targetOrder` 并补用例（`849e339`）——**实测 10 万组（total 1–20000 × 5 个分位）三写法零分歧**，该项由「行为差异」如实降级为「实现收敛」。剩余复审判据：D5 控制面质量闸门（[manage-service#78](https://github.com/tuxbuddy/manage-service/issues/78) 发现 4）与流程项（RFC 缺失、组织仓无文档门禁）。本文状态仍为 **Proposed**，未获组织级 L3 评审。
- 2026-12-14：**D5 复核闭合，复审条件满足**——原判「控制面无入库闸门 + `unsupported/error` 无生产者」经复核**前提不成立**：`bpf-event/v1` 契约没有 quality 字段（`plugindata.TypedItem` 与 ebpf-sensor `emit.go` 均无），控制面是质量态的**派生方**（按 `observed_at` 偏差出 `valid`/`stale`，恒带 reason），没有入站质量可校验；`unsupported`/`error` 属 Evidence Contract 的**采集面**产出（system-monitor / 插件证据面），本表不接收且本仓无写入方 ⇒ 无需代码闸门，改为按事实澄清作用面（manage-service `098da7c`：docs §2.1 标注产出方 + model 常量注释）。至此评审单 §五 判据 1–4 全部满足，**具备转 `Accepted` 条件**；流程项（RFC 缺失、组织仓无文档门禁）继续作为待办，不阻断本 ADR。本文状态仍为 **Proposed**，待组织批准后翻转。
- 2026-12-14：**过审 → Accepted**。组织级 L3 评审（[tuxbuddy/TuxBuddy#27](https://github.com/tuxbuddy/TuxBuddy/issues/27)）判据 1–4 全部满足后由组织批准：D1 走**路径 A** 补实现（`ac96704`，Top-K 随指标面选层进 CH，真实 ClickHouse 24.8 用例背书）、D8 文档失实已更正（`5f6371a` / `d6494bc`）、D2 实现收敛（`849e339`，10 万组穷举零分歧）、D5 复核为作用面澄清（`098da7c`）。状态同步更新本文头部、[ADRs/README.md](./README.md) 目录表与 manage-service `TELEMETRY_STORAGE.md` 头部。流程项（RFC 缺失、组织仓文档门禁）留在评审单继续跟踪，**不随本 ADR 关闭**。