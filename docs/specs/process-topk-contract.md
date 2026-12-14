# Process Top-K Contract（进程级 Top-K 上报与查询契约）

- 契约版本：v0（草案 Draft）
- 状态：**已实现并两仓对齐**（控制面先落地、节点侧随后对齐；字段以代码为准）
- 来源：组织级评审 [TuxBuddy/TuxBuddy#12](https://github.com/tuxbuddy/TuxBuddy/issues/12)（Epic：统一遥测存储）§9 G5 Top-K 侧
- 实现追踪：[manage-service#54](https://github.com/tuxbuddy/manage-service/issues/54)（控制面 `d959b87`）、manage-agent `b4a2ba6`（节点侧契约对齐）、契约文档回写 manage-service `9678cd8`
- 规范只定义接口与语义，不规定实现方式。

## 1. 范围

定义「节点侧按进程聚合的 Top 快照」从采集到消费的跨仓契约：上报面、指标名登记、维度与上限、排名口径、存储与保留。涉及两仓：

- **manage-agent**（采集与上报面）：`internal/httpreport/process_topk.go`、`topk_client.go`；
- **manage-service**（摄取、存储与查询面）：`internal/app/toptelemetry`、`internal/transport/http/parity/metric.go`。

不覆盖：ebpf-sensor 诊断制品内的栈 Top-N（`stackTopK = 16`，属诊断产物，不是持续序列）；主机级指标面（`cpu_usage` / `mem_usage` 等）。

## 2. 上报面（agent → 控制面）

```http
POST /api/v1/agents/{agent_id}/topk
X-Agent-Token: <per-agent 接入令牌>

{
  "metric": "topk.process.cpu_pct",
  "ts": 1797240000,
  "entries": [
    {"pid": 7, "comm": "cpu-hog", "value": 87.5},
    {"pid": 9, "comm": "db", "container": "abc123", "value": 12.1}
  ]}
```

| 字段 | 必填 | 约束 |
| --- | --- | --- |
| `metric` | 是 | 非空、**必带保留前缀 `topk.`**、≤ 64 字节，否则 400 拒收 |
| `ts` | 否 | Unix 秒；缺省服务端当前时间；比服务端晚超过 10 分钟的未来时间回落为当前时间 |
| `entries[].pid` | 是 | 正整数（`uint32`）；`0` 视为非法维度，丢弃并计数 |
| `entries[].comm` | 是 | 非空，按字节截断到 32（`MaxCommLen`） |
| `entries[].container` | 否 | 按字节截断到 128（`MaxContainerLen`）；`/proc` 采集面拿不到容器归属时省略 |
| `entries[].value` | 是 | 浮点；语义由指标名定义（见 §3） |

摄取处理顺序（控制面）：条数硬上限 → 按 `value` 降序截断到 K → 时间戳回落 → 维度校验 → 序列准入 → 落库。

响应：`{"accepted": n, "over_k": m, "dropped": d}`；计数器 `topk_ingest_entries_total{result=...}`、`topk_ingest_snapshots_total{result=accepted|rejected}`。

## 3. 指标名登记（保留前缀 `topk.`）

| 指标名 | 语义 | 生产者 |
| --- | --- | --- |
| `topk.process.cpu_pct` | 单核口径 CPU 占用百分比（100% = 一个核跑满，与 `top` 一致） | manage-agent `/proc` 采集面 |
| `topk.process.rss_kb` | 常驻内存（KiB） | manage-agent `/proc` 采集面 |

新增进程级 Top 序列（如 ebpf-sensor 的 sched 唤醒 / blockio 慢 IO / offcpu 阻塞 / reclaim 站点）须使用 `topk.` 前缀并在此登记；前缀外的进程维度指标不进本契约的查询面。

## 4. 节点侧约束（manage-agent）

| 约束 | 配置 / 常量 | 缺省 |
| --- | --- | --- |
| 开关 | `control_plane.enable_process_top_k` | **false**（默认关闭，按需开启） |
| 每窗口每指标条数 | `control_plane.process_top_k_top_n` | 10（硬上限 50） |
| 采集周期 | `control_plane.process_top_k_interval_sec` | 60 秒（最小 30） |
| 单次扫描进程数 | `control_plane.process_top_k_max_processes` | 4096 |

- 只读遍历 `/proc`，不依赖内核探针与特权（与 ebpf-sensor 的内核事件面互补）。
- **排名不在节点侧固化**：节点侧只截断与组条目，排名由控制面重算 ⇒ 节点换 Top-N 口径或补发批次不会让历史排名漂移。
- **首轮无 CPU 值**：CPU 占用需两次采样差分，第一轮只出内存榜。
- **差分键 `proc_key = pid:启动时刻` 只在节点侧内部使用**（pid 复用后是另一个进程，不能沿用旧基准），**不进上报契约**；控制面序列键是 `(agent, metric, pid, comm, container)`。
- 上报失败**不缓存重传**：Top-K 是当前占资源的快照，过期即无价值。

## 5. 查询面（控制台 → 控制面）

```http
GET /api/v1/projects/{project_id}/metrics/topk?metric=topk.process.cpu_pct&from=...&to=...&agent_id=...&k=10
Authorization: Bearer <控制台 JWT>
```

| 参数 | 缺省 | 约束 |
| --- | --- | --- |
| `metric` | 必填 | 必带 `topk.` 前缀，否则 400 |
| `from` / `to` | 可选 | RFC3339 时间窗 |
| `agent_id` | 0 = 不限 | 单节点过滤 |
| `k` | 10 | 上限 100（`MaxQueryK`） |

- **聚合**：按 `(pid, comm, container)` 分组，返回 `rank / pid / comm / container / sum / avg / samples / points`；`points` 为时间桶点，桶步长 = 窗口跨度 / 100、下限 60 秒。
- **排名口径**：按窗口合计 `sum` 降序取前 k 条；同值按 `pid`、`comm` 稳定排序（结果可复现）。
- **取数上限**：窗口内读取上限 10000 点且**最新优先**，更旧的点不参与聚合（响应不带截断标志位）。
- 响应体：`{"list": [...]}`（原始列表，不包业务字段之外的信封字段）。
- 鉴权：控制台 JWT；项目归属校验与其它项目级查询端点一致。

## 6. 存储与保留

- 落指标面 `metric_samples`（`agent_id` / `metric` / `value` / `tags` / `ts`），索引 `idx_metric_agent_name_ts (agent_id, metric, ts)`；**不新建表**。
- `tags` 形态：`pid=<正整数>,comm=<≤32B>` + 可选 `,container=<≤128B>`（键白名单仅此三个）。
- 启用 ClickHouse 时走指标镜像面（best-effort，§2.6 同款 TTL + 周期 purge），未启用时落关系库并从关系库查；选层口径与指标面完全一致。
- 保留期同 `METRIC_RETENTION_HOURS`，缺省 **720 小时（30 天）**，落在 Epic §9 的 7–30 天区间内。

## 7. 高基数闸门汇总

| 层 | 闸门 | 常量 / 配置 | 超限行为 |
| --- | --- | --- | --- |
| 节点侧 | 每窗口每指标条数 | `process_top_k_top_n` = 10（≤50） | 本地截断 |
| 节点侧 | 扫描进程数 | `process_top_k_max_processes` = 4096 | 停止扫描 |
| 摄取 | 单快照条数 | `MaxEntriesPerSnapshot` = 200 | 截断并计 `snapshot_truncated` |
| 摄取 | 单快照 K | `DefaultTopK` = 10 | 按 value 降序截断并计 `over_k` |
| 摄取 | 维度长度 / 合法性 | `MaxCommLen` 32、`MaxContainerLen` 128、`pid>0`、`comm≠""` | 截断 / 丢弃并计数 |
| 摄取 | 序列基数 | 单 agent 1000（`DefaultMaxSeriesPerAgent`）、全局 20000（`DefaultMaxSeriesGlobal`） | 拒绝新序列 / 淘汰最旧并计数 |
| 查询 | 返回序列数 | `k` ≤ `MaxQueryK` = 100 | 夹紧 |
| 查询 | 窗口取数 | 10000 点、最新优先 | 旧点不参与聚合 |

## 8. 容量口径

1000 节点 × 2 指标 × Top-10 × 60s ≈ **+2.9% 样本/日**（相对《遥测存储设计》§4 的 11.52 亿样本/日基线）⇒ 节点侧默认关闭、按需开启。

## 9. 不做什么（边界）

- 不落全量进程明细（Top-N 截断是硬要求，不自建通用 APM）。
- 不上本地 Prometheus 抓取面（进程维度进 label 会让抓取面基数爆炸）。
- 不在节点侧固化排名；不为进程维度另建表或另立查询协议。

## 10. 关联

- [manage-service#54](https://github.com/tuxbuddy/manage-service/issues/54)（控制面实现与关闭单）
- [manage-service#53](https://github.com/tuxbuddy/manage-service/issues/53)（§9 G5 制品侧，同 Epic）
- [TuxBuddy/TuxBuddy#12](https://github.com/tuxbuddy/TuxBuddy/issues/12)（Epic：统一遥测存储）
- `manage-service/docs/TELEMETRY_STORAGE.md` §1 / §2.7 / §3 / §7（存储设计与保留期）
- `manage-agent/docs/metrics.md`「进程级 Top-K」（节点侧实现与配置）
- [ADR-0002](https://github.com/tuxbuddy/TuxBuddy/blob/main/docs/ADRs/ADR-0002-unified-system-telemetry-storage.md)（状态：Proposed，未代批）