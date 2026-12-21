# 内核遥测正确性台账（Correctness Ledger，TuxBuddy#10 判据对账）

> 状态：生效中 · 2026-12-15 首版对账 · 来源：[TuxBuddy#10](https://github.com/TuxBuddy/TuxBuddy/issues/10) 十项准确性判据
>
> 每项给出：红绿判据（在哪跑、怎么判）与**如实缺口**。CI 分层：容器/单测 CI 为快速档（PR 门禁），
> 真实内核矩阵为判真档（nightly/手动，见 [COMPATIBILITY.md](./COMPATIBILITY.md) §7）。
> 路径可点击（GitHub 主干）；行号为 2026-12-15 对账时点。

| # | 判据 | 红绿判据（快速档） | 真实内核档 | 如实缺口 |
| --- | --- | --- | --- | --- |
| 1 | blockio (dev, sector) 配对 | [blockio_test.go:377](https://github.com/tuxbuddy/manage-agent/blob/main/plugins/ebpf-sensor/internal/probes/blockio/blockio_test.go) 并发同扇区 keep-earliest / 部分完成仅首轮配对 / requeue 自首次 issue 起算 / 乱序标 contended；`:448` 撞键>0 必发 `quality=degraded`+key_collisions，不静默（manage-agent#46） | 矩阵 `blockio` 场景（三档已跑，[run 49301554016](https://github.com/tuxbuddy/deploy/actions/runs/49301554016)） | sim 为 C 侧算法的用户态复刻，非对 BPF 产物的执行验证；split/merge 无单列场景 |
| 2 | Major Page Fault 语义 | [vfs_test.go:169](https://github.com/tuxbuddy/manage-agent/blob/main/plugins/ebpf-sensor/internal/probes/vfs/vfs_test.go) `memory.major_fault` 唯一取 pgmajfault 差值，x86 tracepoint 计数只进本地记录且带口径说明；`:273` vmstat 窗口对账（manage-agent#47） | 矩阵 `vfs` 场景 | 语义是「规避」而非实测对照（无真机 x86 计数差异断言） |
| 3 | IRQ/SoftIRQ 配对 | [irq_test.go:280](https://github.com/tuxbuddy/manage-agent/blob/main/plugins/ebpf-sensor/internal/probes/irq/irq_test.go) 同 CPU 嵌套/同 id 连发/noStart 显式计数/越界进 `irq.stats.out_of_range`+degraded（manage-agent#48） | 矩阵 `irq` 场景 | 跨 CPU 并发同 id 依赖 C 侧 per-CPU 存储，sim 只覆盖单 CPU 交错 |
| 4 | Off-CPU 真实阻塞栈与等待原因 | [offcpu_test.go](https://github.com/tuxbuddy/manage-agent/blob/main/plugins/ebpf-sensor/internal/probes/offcpu/offcpu_test.go) 7 类等待分级、内核栈折叠符号化、发射字段完整性；C 侧 `offcpu_kern.c` prev_state 才记 + 栈抓取 | 无场景 | 等待原因仅任务状态类（无 waker/IO 归因）；只抓内核栈；**不在矩阵 scenarios** |
| 5 | On-CPU 栈符号化 ELF/Build ID | [usersym_test.go](https://github.com/tuxbuddy/manage-agent/blob/main/plugins/ebpf-sensor/internal/probes/profile/usersym_test.go) ELF symtab 解析、`user=elf-symtab` vs `raw-address` 诚实标注、Build ID 全链（note/section/PT_NOTE 回退/stripped→unsupported）（manage-agent 符号化已落地） | 无真机二进制档 | fixture 为合成 ELF；无 PIE/动态库/ASLR 真机解析验证 |
| 6 | 探针租约 | [lease_test.go](https://github.com/tuxbuddy/manage-agent/blob/main/plugins/ebpf-sensor/internal/lease/lease_test.go) 互斥/并发恰一赢家/PID 复用 starttime 判死/损坏回收；[lease_multiprocess_test.go:213](https://github.com/tuxbuddy/manage-agent/blob/main/plugins/ebpf-sensor/internal/lease/lease_multiprocess_test.go) 多进程 re-exec 就绪栅栏恰一赢家、SIGKILL 半写可回收（#49）；Rust 读端 [probelease.rs:305](https://github.com/tuxbuddy/system-monitor/blob/main/crates/monitor-linux/src/probelease.rs) fail-closed | 双语言端到端并发抢租约缺真机档 | 各端各自单元口径，跨端 e2e 缺 |
| 7 | 容器关联（真实 K8s，短生命周期） | [k8s-enrichment-e2e.sh](https://github.com/tuxbuddy/manage-agent/blob/main/scripts/ci/k8s-enrichment-e2e.sh) kind 集群三判据（长生命周期/短生命周期负缓存窗口命中/无 CRI socket），断言 container_id/namespace/pod_name/pod_uid；CI 缺 kind 即硬失败（#63） | 同左（本身就是真机档） | 仅手动 dispatch 无定时回归；单节点单 CRI；富化口径为 Top-K 采样可达性 |
| 8 | 本地持久化容量预算 | [budget_test.go](https://github.com/tuxbuddy/manage-agent/blob/main/plugins/ebpf-sensor/internal/budget/budget_test.go) 超限结构化 `OverLimitError`/16 并发精确/percpu·hash·LRU·ringbuf 估算/默认 32MiB；溢出可观测散证（key_collisions、out_of_range、truncated_lines） | `budget.status` 运行期发射 | 判据口径是 **BPF map 内存预算**；磁盘持久化统一预算与磁盘满溢出无测试（manage-agent#42 线） |
| 9 | README 进度与实现自动对账 | [readmecheck_test.go:37](https://github.com/tuxbuddy/manage-agent/blob/main/plugins/ebpf-sensor/internal/readmecheck/readmecheck_test.go) progress-json 与注册表逐字节一致；契约向量 [TestKindTableMatchesSharedVectors](https://github.com/tuxbuddy/manage-agent/blob/main/plugins/ebpf-sensor/internal/bpfevent/bpfevent_test.go) + `contract-vectors` CI job（#50） | — | 勾选型人工条目仍靠人工；向量对账拉远端 main，本地未推契约不对账 |
| 10 | 真实内核集成测试（多内核/多架构） | 矩阵唯一源 [kernel-matrix-tiers.yaml](https://github.com/tuxbuddy/deploy/blob/main/scripts/ci/kernel-matrix-tiers.yaml)（schema `ebpf-kernel-matrix-tiers/v1`）+ 消费器 `--self-test` 漂移闸 + [ebpf-kernel-matrix.yaml](https://github.com/tuxbuddy/deploy/blob/main/.github/workflows/ebpf-kernel-matrix.yaml)；三档 old/new/arm64（QEMU）+ correctness 场景（#46/#47/#48）+ 报告 sha256 对账；system-monitor 侧 [verify-ebpf-kernel.sh](https://github.com/tuxbuddy/system-monitor/blob/main/scripts/verify-ebpf-kernel.sh) | 同左（本身就是判真档）；arm64 判真记录见 [COMPATIBILITY.md](./COMPATIBILITY.md) §7.2 | 仅 nightly/手动不在 PR 门禁；场景仅 blockio/vfs/irq；无 4.19 档；nightly 首次绿跑待验证（见 §7.2 如实披露） |

## 结论（2026-12-15）

- **十项判据全部具备红绿可判的用例或对账判据**（快速档 `go test` / `cargo test` / 脚本断言；判真档为三档内核矩阵与 kind 联调）——[TuxBuddy#10](https://github.com/TuxBuddy/TuxBuddy/issues/10) 验收项①达成。
- **最大剩余缺口**（改进项，不阻塞验收，随矩阵演进消化）：①矩阵 scenarios 扩到 offcpu/profile/tcp/oom/reclaim；②矩阵纳入 PR 门禁抽样或 nightly 绿跑确认；③补 4.19 档；④判据 8 的磁盘持久化预算（manage-agent#42）；⑤判据 7 的定时回归与多 CRI。
- 国产 Linux（麒麟/统信/欧拉）真实跑测**不属于本台账十项**，由 [system-monitor#73](https://github.com/TuxBuddy/system-monitor/issues/73) / [TuxBuddy#11](https://github.com/TuxBuddy/TuxBuddy/issues/11) 承接，仍 OPEN。
