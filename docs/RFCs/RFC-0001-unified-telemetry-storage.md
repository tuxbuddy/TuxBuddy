# RFC-0001：统一遥测存储的跨仓契约（分层、分位口径、时间语义、幂等与进程级 Top-K）

- 状态：**Implemented**（补记：本 RFC 按 GOVERNANCE §3「跨两仓行为变更先提 RFC」补记**已实施**的契约变更，作为流程档案；决策本身见 [ADR-0002](../ADRs/ADR-0002-unified-system-telemetry-storage.md)，实现与文档已落地，故直接标 Implemented 而非从 Draft 走起）
- 日期：2026-12-14（补记日；契约首次落地 2026-12-14）
- 作者：组织维护者（经 [TuxBuddy#27](https://github.com/tuxbuddy/TuxBuddy/issues/27) L3 评审补记）
- 影响仓库：[manage-service](https://github.com/TuxBuddy/manage-service)（控制面存储与查询）、[manage-agent](https://github.com/TuxBuddy/manage-agent)（采集与上报）、[TuxBuddy](https://github.com/TuxBuddy/TuxBuddy)（本规范与 [ADR-0002](../ADRs/ADR-0002-unified-system-telemetry-storage.md)）
- 关联：[TuxBuddy#12](https://github.com/tuxbuddy/TuxBuddy/issues/12)（Epic，已关闭）、[TuxBuddy#27](https://github.com/tuxbuddy/TuxBuddy/issues/27)（L3 评审记录）、[manage-service#42](https://github.com/tuxbuddy/manage-service/issues/42)（设计文档）、[manage-service#78](https://github.com/tuxbuddy/manage-service/issues/78)（评审整改）、[process-topk-contract.md](../specs/process-topk-contract.md)（Top-K 契约规范）

## 动机（Why）

组织级评审（2026-12-13）确认产品定位收敛为 Linux-first 后，遥测链路暴露出三个**必须一次定死**的问题，否则 1000 节点规模（约 11.52 亿样本/日）下无法运维：

1. **分层未定**：高频内核遥测若全落关系库，写入放大与表膨胀不可控（当时 manage-service 无 ClickHouse 路径，见 [manage-service#8](https://github.com/tuxbuddy/manage-service/issues/8)）；
2. **分位口径未定**：跨节点若对各节点 P99 取平均，结果无物理意义且系统性低估长尾——而「集群 P99 怎么算」在当时**没有任何文档能回答**；
3. **容量无闸**：无 TTL、无存储层 rollup 的只增不减存储必然失控（当时关系库 BPF 表无清理路径，见 [manage-service#43](https://github.com/tuxbuddy/manage-service/issues/43)）。

同时，agent 与控制面之间**已经存在**隐式契约却无处登记：桶边界（`le`）、`observed_at`/`ingested_at` 时间语义、`event_id` 幂等指纹、质量四态。契约散落在两侧代码里，改动前无法判断影响面——这正是本 RFC 要固化的东西。

## 方案（What）

### 1. 分层（按数据类两型）

| 数据类 | 落点 | 说明 |
| --- | --- | --- |
| 资产 / 配置 / 用户 / 任务 | 关系库 | 低频可变，需要事务与外键 |
| eBPF 直方图、内核异常事件 | **双写**：关系库（近期）+ ClickHouse（长期分析） | 关系库保近期可查（CH 未启用时主链路不受影响），CH 保长期 |
| 系统基础指标、进程级 Top-K | **选层**：配置了 CH 只写镜像面，未配置才落关系库 | 两者不同时写——否则两库分叉、容量翻倍、清理要管两处 |
| Profiling 制品（火焰图/调用栈/大诊断包） | 本地文件 CAS（`objects/<sha[:2]>/<sha>`）+ 元数据落关系库 | 关系库与 CH 都不适合大二进制；按引用计数回收 |

> **注**：ADR-0002 标题的「双写分层」在 2026-12-14 L3 评审中被判定为**需按数据类澄清**（指标面实为选层、Top-K 当时无 CH 路径），整改走「补实现」路径：Top-K 改走指标面选层存储（manage-service `ac96704`，真实 ClickHouse 24.8 用例背书），口径按上表写进设计文档 §1 分层原则 4（`d6494bc`）。

### 2. 分位口径（唯一）

- 跨节点聚合**必须按 `le` 合并累计桶后在合并桶上取分位**，禁止对各节点 P99 取平均；
- 目标序 `ceil(total × q)`（最近秩），取累计计数达到目标的第一个桶上界；控制面 `bpftelemetry.targetOrder` 与节点侧 `bpfevent.HistogramSummaryOf` 同口径（实测 10 万组穷举零分歧）；
- 桶集合与上报总量不自洽时**显式拒绝合并**（不静默错并）；稀疏尾桶按样本结转，保证曲线单调。

### 3. 时间与质量语义

- `observed_at`（内核/节点发生时间，补发不覆盖）与 `ingested_at`（服务端入库时间）严格分离；未来偏差 > 10 分钟回落为当前时间，历史补发按独立窗口接收（缺省 24h，超窗以 `stale` 落库保留原时间）；
- 质量四态 `valid / stale / unsupported / error`，非 `valid` 必带 `reason`。**作用面**：BPF 遥测表的 quality 由**控制面派生**（`bpf-event/v1` 契约无 quality 字段，只产出 `valid`/`stale`）；`unsupported`/`error` 由**采集面证据契约**产出（[evidence-contract.md §3](../specs/evidence-contract.md)），能力缺失的表现是「不产出该条」而非落 0 冒充。

### 4. 幂等

事件与直方图批次的 `event_id` 按内容指纹（sha256，含 agent/plugin/kind/observed_at/unit/资源/标签/桶值）计算并加唯一索引（`uq_bpf_hist_event` / `uq_bpf_event_id`），agent 重试与 spool 补发不产生重复行，也不产生重复告警；重复行不落库也不镜像。

### 5. 降采样与容量

- 节点侧**不做**降采样决策；存储层 rollup 1m/5m/1h 只在控制面生成，且**沿用原始层 `le`** 不重新分桶；
- 保留期同源：`bpf_telemetry.retention_hours`（缺省 720h）同时驱动关系库每小时清理与 CH 表级 TTL + 同 cutoff 主动 purge；指标面同理走 `METRIC_RETENTION_HOURS`；
- 查询响应标注数据粒度字段 `granularity`（`raw/1m/5m/1h`）。

### 6. 进程级 Top-K（跨仓上报契约）

```http
POST /api/v1/agents/{agent_id}/topk
{"metric":"topk.process.cpu_pct","ts":1797240000,
 "entries":[{"pid":7,"comm":"cpu-hog","value":87.5}]}
```

- `metric` 必带保留前缀 `topk.`（否则 400）；条目字段 `pid/comm/container?/value`；
- 摄取闸门：单快照 ≤ 200 条、按 value 降序截断 K=10、维度白名单（`pid` 正整数 / `comm` ≤32B / `container` ≤128B）、序列键 `(agent, metric, pid, comm, container)` 单 agent ≤1000 / 全局 ≤20000；
- 查询 `GET /projects/{project_id}/metrics/topk?metric=topk.*&from&to&k`：按窗口合计降序排名（同值 pid/comm 稳定排序），`k` 缺省 10、上限 100，窗口取数上限 10000 点且最新优先；
- 节点侧只截断与组条目、**不固化排名**（排名由控制面重算），采集走 `/proc` 只读遍历（不依赖内核探针与特权）。完整字段与上限见 [process-topk-contract.md](../specs/process-topk-contract.md)。

## 兼容与迁移（Compat）

- **不破坏既有配对**：全部为**新增端点 / 新增字段 / 新增表**，`POST /agents/:id/metrics`、`POST /agents/:id/plugin-data`（data_type 41/42）等既有面行为不变；
- **ClickHouse 是可选项**：未配置时全链路走关系库，配置后按上表选层/双写切换——降级行为明确（关系库可查），不静默丢数据（[COMPATIBILITY.md](../COMPATIBILITY.md) 的 CH 降级要求）；
- **指标名保留前缀** `topk.` 属命名空间预留，新增进程级序列必须登记（契约规范 §3）；
- **契约版本**：`bpf-event/v1` schema 版本化；破坏性变更须走 COMPATIBILITY §5 的兼容窗口 + 本 RFC 流程；
- **历史数据**：既有 `metric_samples` / `bpf_*` 行无需迁移（字段只增不改）。

## 备选方案（Alternatives）

| 方案 | 为何不选 |
| --- | --- |
| 全部落 ClickHouse | CH 不可用时主链路降级；小规模部署过重；资产类数据不适合 |
| 全部落关系库 | 高频内核遥测写入放大与膨胀不可控，1000 节点撑不住 |
| 节点侧预聚合后上报 | 多节点口径分裂、桶边界不一致即错并；节点算力成本转嫁给被观测主机 |
| Top-K 独立建表 | 同表继承指标面的 CH 镜像 / 保留期 / 选层三面，避免再造一套存储与清理 |
| Top-K 排名在节点侧固化 | 节点换 Top-N 口径或补发历史批次会让历史排名漂移 ⇒ 排名统一由控制面重算 |

## 落地计划（Rollout）

| 仓库 | 改动 | issue |
| --- | --- | --- |
| manage-service | 设计文档 + 分层/TTL/rollup/合并口径实现 + 真实环境验证 | [#42](https://github.com/tuxbuddy/manage-service/issues/42)、[#43](https://github.com/tuxbuddy/manage-service/issues/43)、[#44](https://github.com/tuxbuddy/manage-service/issues/44)、[#45](https://github.com/tuxbuddy/manage-service/issues/45)、[#46](https://github.com/tuxbuddy/manage-service/issues/46)、[#49](https://github.com/tuxbuddy/manage-service/issues/49)、[#52](https://github.com/tuxbuddy/manage-service/issues/52) |
| manage-service | Profiling 制品存储归属 + 进程级 Top-K 控制面（摄取/闸门/查询） | [#53](https://github.com/tuxbuddy/manage-service/issues/53)、[#54](https://github.com/tuxbuddy/manage-service/issues/54) |
| manage-agent | `/proc` 进程级 Top-K 采集面 + 按本 RFC 契约上报 | manage-agent（`35df702`、`b4a2ba6`） |
| manage-service | L3 评审整改：Top-K 接 CH 选层、文档失实更正、目标序收敛、质量作用面澄清 | [#78](https://github.com/tuxbuddy/manage-service/issues/78) |
| TuxBuddy | 本 RFC、[ADR-0002](../ADRs/ADR-0002-unified-system-telemetry-storage.md)、[process-topk-contract.md](../specs/process-topk-contract.md) | [#12](https://github.com/tuxbuddy/TuxBuddy/issues/12)、[#27](https://github.com/tuxbuddy/TuxBuddy/issues/27) |

## 验收标准（Acceptance）

- [x] 分层按数据类写死并落文档（设计文档 §1 分层原则 4，`d6494bc`）；
- [x] 分位口径有禁平均与桶自洽用例背书（`merge_test.go:66` / `:239`、`rollup_test.go:169`）；
- [x] TTL 同源同参并经真实 ClickHouse 24.8 验证（[manage-service#49](https://github.com/tuxbuddy/manage-service/issues/49)）；
- [x] 容量模型经真实 MySQL 8.0 验证、各层行数与分位一致（[manage-service#52](https://github.com/tuxbuddy/manage-service/issues/52)）；
- [x] 幂等唯一索引与去重短路有用例（`uq_bpf_hist_event` / `uq_bpf_event_id`，重复即不 mirror）；
- [x] Top-K 契约两侧对齐并有跨仓字节级回归（manage-agent `b4a2ba6`、manage-service `8e8806a`）；
- [x] Top-K 随指标面进 CH（真实 CH 24.8：关系库 0 行 + 镜像面可查 + 查询一致，`ac96704`）；
- [x] 组织级 L3 评审通过，[ADR-0002](../ADRs/ADR-0002-unified-system-telemetry-storage.md) 转 **Accepted**（[TuxBuddy#27](https://github.com/tuxbuddy/TuxBuddy/issues/27)）。