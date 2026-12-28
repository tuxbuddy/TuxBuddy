# TuxBuddy 路线图（ROADMAP）：2026.12 – 2027.11 · Linux-first

> 状态：生效中 · 来源：2026-12-13 组织级评审（Linux-first 收敛，[TuxBuddy#8](https://github.com/TuxBuddy/TuxBuddy/issues/8)）+ 各仓 open issue backlog
>
> **定位**：AI-Native Linux System Observability & Diagnostics Ecosystem（AI 原生 Linux 系统可观测与故障诊断生态）。Linux 是核心 · eBPF 是技术壁垒 · Kubernetes 是观测场景 · AI 是诊断放大器。
>
> **排期声明**：以下窗口是规划目标，依赖测试环境与人力投入，不作为对外承诺。阶段推进以 issue 关闭为准，本文只引用 issue，不复制内容。能力范围判据：**这项能力能否帮助用户更好地了解、诊断或维护 Linux 系统？**

## 总览

[第一阶段 P0 验收](plans/2027/p0-results.md) 列出已测版本、发布限制和复跑记录。[A08 与 A09 进展](plans/2027/a08-a09.md) 记录跨应用退出、个人终端和首次诊断的试用方法。

2027 年的滚动排期见 [项目家族规划](plans/2027/README.md) 和 [执行清单](plans/2027/execution.md)。由 [#36](https://github.com/tuxbuddy/TuxBuddy/issues/36) 汇总各仓证据。本轮排期不涉及 Rust 项目，现行阶段和 v1.0 门槛保持不变。

[2026-12-28 发布证据复盘](plans/2027/phase-c-p0.md) 按下文 12 项门槛列出适用版本、失败与未测项，未调整年度目标。

| 阶段 | 窗口 | 主题 | 主线 |
| --- | --- | --- | --- |
| [v0.2](#v02-内核观测基础) | 2027 Q1 | 内核观测基础 | 观测数据准确性优先：真实内核兼容矩阵 · 探针正确性 · 遥测传输可靠性 · 硬件资产 · 统一资源身份 |
| [v0.4](#v04-深度系统观测) | 2027 Q2 | 深度系统观测 | CPU / 内存 / 网络 / IO / 文件系统 / 硬件健康全量观测，准确回答资源瓶颈 |
| [v0.6](#v06-容器系统观测) | 2027 Q2–Q3 | 容器系统观测 | 多集群 Node / Pod / Container / Cgroup → Linux 内核资源关联（不做 K8s 控制面管理） |
| [v0.8](#v08-智能系统诊断) | 2027 Q3–Q4 | 深度诊断与 AI | 专业 Agent · 诊断模板 · 性能剖析 · 证据关联 · 异常自动取证 · 修复效果验证 |
| [v1.0](#v10-生产级与发布门槛) | 2027 Q4 | 生产级交付 | 采集准确率 · 系统开销 · 真实内核兼容性 · 长稳 · 大规模接入 · 诊断准确率 |

Linux 产品线包括 **Manage**（集中式系统观测与运维，manage / manage-service / manage-agent / manage-frontend）· **System Monitor**（独立深度系统诊断工具）· **TuxBuddy AI**（智能系统诊断助手）。三者可独立使用，也可组合使用。

**独立集群产品**　KuBuddy 单独维护控制台、服务端和 SDK。下表的容器观测阶段与十集群只读门槛适用于 Manage。集群管理权限、版本切换及互操作范围见 [ADR-0003](./ADRs/ADR-0003-product-scope.md) 和 [#47](https://github.com/tuxbuddy/TuxBuddy/issues/47)。

**可选协作服务**　[Ark](https://github.com/tuxbuddy/ark) 独立发布。已验证环境同步、主机归属查询、批次撤回、普通成员权限和跨部门移动。告警通知和处置由 Manage 负责。已验证 Ark 按 Manage 部门授权和两个发起方向的统一退出。真实模型调用及直接在 Zeus 退出后的后端通知仍待验证，见 [RFC-0002](./RFCs/RFC-0002-manage-ark.md)。

## v0.2 内核观测基础

**目标**：重点不是新增业务，而是**观测数据的准确性**。真实内核兼容矩阵、探针正确性、遥测传输可靠性、硬件资产、基础系统指标、统一资源身份。

| 方向 | 内容 | 跟踪 issue |
| --- | --- | --- |
| 定位收敛 | 产品定位 / 能力范围（核心·重要·可选·不做）/ K8s 观测边界全组织对齐 | [TuxBuddy#8](https://github.com/TuxBuddy/TuxBuddy/issues/8)、[TuxBuddy#9](https://github.com/TuxBuddy/TuxBuddy/issues/9) |
| 遥测正确性 | 内核遥测正确性测试套件：blockio 配对、Major Fault 语义、IRQ/SoftIRQ 配对、租约原子性、README 自动对账 | [TuxBuddy#10](https://github.com/TuxBuddy/TuxBuddy/issues/10)、[manage-agent#46](https://github.com/TuxBuddy/manage-agent/issues/46)、[manage-agent#47](https://github.com/TuxBuddy/manage-agent/issues/47)、[manage-agent#48](https://github.com/TuxBuddy/manage-agent/issues/48)、[manage-agent#49](https://github.com/TuxBuddy/manage-agent/issues/49)、[manage-agent#50](https://github.com/TuxBuddy/manage-agent/issues/50) |
| 兼容矩阵 | 真实内核 × 多架构（AMD64/ARM64/国产 Linux）兼容矩阵与降级判据；容器 CI 不替代真实内核测试 | [TuxBuddy#11](https://github.com/TuxBuddy/TuxBuddy/issues/11)、[manage-agent#30](https://github.com/TuxBuddy/manage-agent/issues/30)、[deploy#4](https://github.com/tuxbuddy/deploy/issues/4)、[manage-agent#25](https://github.com/TuxBuddy/manage-agent/issues/25) |
| 遥测存储设计 | 统一遥测存储分层（PG/ClickHouse/S3）、直方图合并口径（集群 P99 禁止节点平均）、容量预算 | [TuxBuddy#12](https://github.com/TuxBuddy/TuxBuddy/issues/12)、[manage-service#42](https://github.com/Tuxbuddy/manage-service/issues/42)（设计文档 [TELEMETRY_STORAGE.md](https://github.com/tuxbuddy/manage-service/blob/main/docs/TELEMETRY_STORAGE.md) + [ADR-0002](https://github.com/TuxBuddy/TuxBuddy/blob/main/docs/ADRs/ADR-0002-unified-system-telemetry-storage.md)）、[manage-service#8](https://github.com/TuxBuddy/manage-service/issues/8)、[manage-agent#42](https://github.com/TuxBuddy/manage-agent/issues/42) |
| 硬件资产与坏盘预警 | 块设备 I/O 错误、SMART/NVMe/EDAC/hwmon 多源硬件健康采集 | [TuxBuddy#13](https://github.com/TuxBuddy/TuxBuddy/issues/13)、[manage-agent#44](https://github.com/TuxBuddy/manage-agent/issues/44) |
| 统一资源身份 | Resource Contract 落地：稳定 resource_id 贯通任务与证据 | [manage-service#6](https://github.com/TuxBuddy/manage-service/issues/6) |
| 遥测传输可靠性 | Outbox 断线补发、分级丢弃策略、本地持久化容量口径 | [manage-agent#3](https://github.com/TuxBuddy/manage-agent/issues/3)、[manage-agent#8](https://github.com/TuxBuddy/manage-agent/issues/8)、[manage-agent#42](https://github.com/TuxBuddy/manage-agent/issues/42) |
| AI 诊断入口（提前） | L1→L2：内核异常告警自动触发限时诊断（从 v0.8 提前为重点项） | [manage-service#10](https://github.com/TuxBuddy/manage-service/issues/10) |

**验收目标**：正确性套件 10 项判据全部红绿可判；探针在能力缺失内核上按 capability 自动降级且证据标注 quality；兼容矩阵有真实内核报告；P99 聚合口径有用例背书。

## v0.4 深度系统观测

**目标**：建立 CPU、内存、网络、IO、文件系统、硬件健康等完整系统观测能力，**准确回答系统资源瓶颈问题**。

| 方向 | 内容 | 跟踪 issue |
| --- | --- | --- |
| CPU / Off-CPU Profiling | On-CPU 符号化（ELF/Build ID、pprof、Cgroup 过滤）、Off-CPU 真实阻塞栈与等待原因、CPU Throttling / NUMA / 调度瓶颈 | [TuxBuddy#15](https://github.com/TuxBuddy/TuxBuddy/issues/15)、[manage-agent#16](https://github.com/TuxBuddy/manage-agent/issues/16) |
| 进程与容器性能诊断 | FD 泄漏、线程增长、锁等待、Cgroup 限流、PSI/Swap/NUMA/缺页、Pod IO 与网络瓶颈 | [TuxBuddy#14](https://github.com/TuxBuddy/TuxBuddy/issues/14) |
| 硬件健康与可靠性 | 多源硬件健康趋势与异常预警（不承诺预测所有硬件故障） | [TuxBuddy#13](https://github.com/TuxBuddy/TuxBuddy/issues/13)、[manage-agent#44](https://github.com/TuxBuddy/manage-agent/issues/44) |
| 存储 / 文件系统 / 网络观测 | Block IO Error、SMART、NVMe Health、inode/FS 错误/fsync、DNS、软中断瓶颈、连接追踪、MTU | [TuxBuddy#14](https://github.com/TuxBuddy/TuxBuddy/issues/14)、[manage-agent#11](https://github.com/TuxBuddy/manage-agent/issues/11)、[manage-agent#21](https://github.com/TuxBuddy/manage-agent/issues/21) |
| Agent 自监控 | 探针开销、BPF Map 用量、数据丢失、遥测积压 | [manage-agent#42](https://github.com/TuxBuddy/manage-agent/issues/42)、[manage-agent#14](https://github.com/TuxBuddy/manage-agent/issues/14) |
| 系统巡检 | 基线检查、配置差异、风险评估（Reconcile 收缩为 Agent 配置与系统基线） | [manage-agent#28](https://github.com/TuxBuddy/manage-agent/issues/28) |

**验收目标**：「业务慢但 CPU 不高」类场景可凭 Off-CPU + Throttling + PSI 证据定位根因候选；硬件五源（SMART/NVMe/EDAC/hwmon/dmesg）接入并产出结构化证据。

## v0.6 容器系统观测

**目标**：多 Kubernetes 集群下 Node、Pod、Container、Cgroup 的系统资源关联——**从 Pod 深入到 Linux 内核**。不建设 K8s 控制面管理能力（边界见 [TuxBuddy#9](https://github.com/TuxBuddy/TuxBuddy/issues/9)）。

| 方向 | 内容 | 跟踪 issue |
| --- | --- | --- |
| K8s 观测边界 | 只读 Metadata Collector、Node 资产发现、Pod/Container 元数据关联、Cluster/Node/Pod UID ↔ Host ID 统一 | [TuxBuddy#9](https://github.com/TuxBuddy/TuxBuddy/issues/9)、[manage-service#7](https://github.com/TuxBuddy/manage-service/issues/7) |
| 容器级观测 | Cgroup / CRI / K8s 元数据关联，短生命周期容器不丢 | [manage-agent#15](https://github.com/TuxBuddy/manage-agent/issues/15)、[system-monitor#56](https://github.com/TuxBuddy/system-monitor/issues/56) |
| Pod 系统瓶颈 | CPU Throttling、内存压力、IO 延迟、TCP 重传、OOM 根因分析 | [TuxBuddy#14](https://github.com/TuxBuddy/TuxBuddy/issues/14) |
| 运行环境健康 | Kubelet、Containerd/CRI-O、CNI、CSI、CoreDNS 故障诊断、K8s Event 关联 | [TuxBuddy#9](https://github.com/TuxBuddy/TuxBuddy/issues/9) |
| 系统运维（受控） | 受控命令、配置变更、服务管理、节点本地策略拒绝权 | [manage-agent#29](https://github.com/TuxBuddy/manage-agent/issues/29)、[manage-agent#6](https://github.com/TuxBuddy/manage-agent/issues/6) |
| 可选模块 | 软件仓库域解耦（RPM/DEB，降低功能扩展优先级） | [manage-service#11](https://github.com/TuxBuddy/manage-service/issues/11) |

**验收目标**：一个 Pod 异常可下钻到具体内核资源瓶颈并有证据链；只读边界由 Capability Contract 机器可读清单背书。

## v0.8 智能系统诊断

**目标**：异常发现 → 系统取证 → 瓶颈定位 → 根因分析 → 建议 → 效果验证。自动执行修复是可选扩展，不是产品成立的必要条件。

| 方向 | 内容 | 跟踪 issue |
| --- | --- | --- |
| 专业 Agent | System / CPU / Memory / Storage / Network / Hardware / Container / Kernel 八类配置化 Agent Profile（复用 goagent-kernel/runtime，不新建仓库） | [TuxBuddy#16](https://github.com/TuxBuddy/TuxBuddy/issues/16)、[ai-service#4](https://github.com/TuxBuddy/ai-service/issues/4)、[ai-service#3](https://github.com/TuxBuddy/ai-service/issues/3) |
| 证据驱动诊断 | 消费 Evidence Contract 的诊断编排与按需探针工具，结论 100% 引用 evidence_id | [ai-service#5](https://github.com/TuxBuddy/ai-service/issues/5)、[manage-service#9](https://github.com/TuxBuddy/manage-service/issues/9) |
| L1→L2 闭环 | 告警规则自动触发限时诊断（冷却、并发上限、本地策略优先），延续 v0.2 提前项 | [manage-service#10](https://github.com/TuxBuddy/manage-service/issues/10) |
| 系统健康工作台 | 前端导航重构为系统观测工作台（健康总览 / 瓶颈分布 / 内核异常时间线 / AI 诊断报告） | [TuxBuddy#17](https://github.com/TuxBuddy/TuxBuddy/issues/17)、[manage-frontend#5](https://github.com/TuxBuddy/manage-frontend/issues/5)、[manage-frontend#6](https://github.com/TuxBuddy/manage-frontend/issues/6) |
| 效果验证 | 修复后复采指标验证，形成闭环「验证」阶段 | [TuxBuddy#16](https://github.com/TuxBuddy/TuxBuddy/issues/16) |
| 边缘离线（并行） | 离线采集与本地诊断为主，不建完整边缘自治管控 | [TuxBuddy#18](https://github.com/TuxBuddy/TuxBuddy/issues/18)、[deploy#8](https://github.com/tuxbuddy/deploy/issues/8)、[manage-agent#43](https://github.com/TuxBuddy/manage-agent/issues/43) |
| 外部观测集成（并行） | Prometheus / OTel / Alertmanager / DeepFlow 接入闭环「发现」；通用告警平台不做 | [TuxBuddy#19](https://github.com/TuxBuddy/TuxBuddy/issues/19) |

**验收目标**：注入 OOM / run queue P99 异常后，规则自动创建带 TTL 的诊断任务，产出可追溯 evidence_id 的归因与修复建议，外部变更后复采可验证效果；标准故障集有根因命中率基线。

## v1.0 生产级与发布门槛

**目标**：重点验证采集准确率、系统开销、真实内核兼容性、长期运行稳定性、大规模数据接入与诊断准确率。按下列**发布门禁**逐条验收，任何一条不达标即阻塞 1.0 发布。

| # | 门槛 | 度量方式 | 关联 |
| --- | --- | --- | --- |
| 1 | 1000 节点规模压测 | 1000 节点、60s 心跳 + 常驻指标上报下，控制面 API P99 < 500ms、无消息积压告警；出具压测报告 | [manage-service#15](https://github.com/tuxbuddy/manage-service/issues/15)、[TuxBuddy#12](https://github.com/TuxBuddy/TuxBuddy/issues/12) |
| 2 | K8s 观测接入验证 | ≥10 个真实/仿真集群经只读 Metadata Collector 接入，Pod→内核资源关联全链路可用；无任何 K8s 写操作面 | [TuxBuddy#9](https://github.com/TuxBuddy/TuxBuddy/issues/9)、[manage-service#7](https://github.com/TuxBuddy/manage-service/issues/7) |
| 3 | 控制面 3 副本 HA | 故障注入副本切换，进行中任务零丢失、零重复副作用（fencing 审计） | deploy#2、manage-service#1 |
| 4 | Agent 资源占用 | 常驻态 RSS ≤ 50 MiB、稳态 CPU ≤ 1%（单核，5 分钟均值），压测报告附曲线 | [manage-agent#52](https://github.com/tuxbuddy/manage-agent/issues/52) |
| 5 | 遥测正确性 | 正确性套件 10 项判据全绿（真实内核档）；blockio / Major Fault / IRQ 配对用例通过 | [TuxBuddy#10](https://github.com/TuxBuddy/TuxBuddy/issues/10) |
| 6 | 兼容矩阵 | AMD64 + ARM64 × 主流/国产 Linux 内核矩阵绿，降级语义一致 | [TuxBuddy#11](https://github.com/TuxBuddy/TuxBuddy/issues/11)、[manage-agent#30](https://github.com/TuxBuddy/manage-agent/issues/30) |
| 7 | 任务可靠性 | 断链/超时/副本切换注入用例下，任务终态收敛正确（Unknown→对账→终态），无僵尸执行（探针/命令残留为零） | manage-service#3、manage-agent#3 |
| 8 | 高危动作全量审计 | 高危能力（capability 审批级）100% 有审批凭证 + 审计记录；抽样回放可还原"谁、何时、对哪台节点、做了什么、结果如何" | manage-agent#6、manage-service#9 |
| 9 | ≥30 类故障用例 | 建立故障用例库（CPU/内存/IO/网络/容器/K8s…），端到端跑通"发现→定位→采集→分析→规划→审批→执行→验证"的比例与清单留档（未打通阶段如实标注） | [closed-loop.md](./closed-loop.md) |
| 10 | 安全专项 | release 硬校验全绿；权限矩阵复核；高危动作越权/重放/参数篡改用例全部被拒并有审计 | [SECURITY.md](./SECURITY.md) §4 全部 P0 关闭 |
| 11 | 容灾 | 备份/恢复 E2E（deploy#6）：数据丢失窗口 ≤ 1 个备份周期，RTO 有实测数字 | deploy#6 |
| 12 | AI Eval 三项指标 | ① 诊断准确率（标准故障集根因命中率，目标值随基线评审定）；② 结论证据可追溯率（引用 evidence_id 比例 = 100%）；③ 高危动作审批覆盖率（= 100%） | [ai-service#5](https://github.com/TuxBuddy/ai-service/issues/5)、[ai-service#4](https://github.com/TuxBuddy/ai-service/issues/4) |

## 维护

- 阶段进入/退出在组织级评审（L3）上决议，本文件同步更新状态；新 backlog issue 归入对应阶段并回填链接。
- 组织级 Epic 清单见 [TuxBuddy#8](https://github.com/TuxBuddy/TuxBuddy/issues/8)–[#19](https://github.com/TuxBuddy/TuxBuddy/issues/19)（P0×5 / P1×5 / P2×2）。
- 与各仓 README 版本声明的一致性纳入 GOVERNANCE §6 的文档核对。
