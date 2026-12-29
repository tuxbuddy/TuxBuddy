<div align="center">

<img src="assets/icon.svg" width="128" alt="TuxBuddy icon" />

# TuxBuddy

**A penguin buddy for your Linux.**

深入系统，洞察内核——让每一台 Linux 主机更可观测、更易诊断、更可靠。

[Website](https://tuxbuddy.github.io) · [GitHub Org](https://github.com/TuxBuddy)

</div>

---

## What is TuxBuddy?

TuxBuddy is an AI-native **Linux system observability & diagnostics ecosystem**: eBPF kernel observability, performance diagnosis, hardware health, and AI-driven root-cause analysis — across bare metal, VMs, Kubernetes nodes and edge devices. Manage traces Pods and cgroups to the Linux kernel with read-only access. KuBuddy handles cluster changes in its own console and approval flow.

TuxBuddy 是 AI 原生的 **Linux 系统可观测与故障诊断生态**：eBPF 内核观测、性能诊断、硬件健康与 AI 根因分析，横向覆盖裸金属 / 虚拟机 / Kubernetes / 边缘设备，纵向深入硬件、内核、进程、线程与容器。Manage 只读观测 Kubernetes。KuBuddy 独立管理集群及变更审批，双方不共享会话或操作权限。详见[产品分工](docs/ADRs/ADR-0003-product-scope.md)。

## Capability Map

| Capability | Description | 简述 |
|---|---|---|
| **Kernel Observability** | eBPF probes: scheduler, IO, TCP, OOM, IRQ — down to the kernel | eBPF 内核观测 |
| **System Diagnostics** | CPU / memory / storage / network bottleneck root-causing | 系统瓶颈根因定位 |
| **Hardware Health** | SMART · NVMe · EDAC · hwmon · MCE · PCIe AER, multi-source | 硬件健康与坏盘预警 |
| **Container & K8s Observation** | Pod → Cgroup → Process → Kernel resource correlation (read-only) | 容器与 K8s 系统观测（只读） |
| **AI Diagnosis** | Evidence-driven root cause analysis with professional agents | AI 证据驱动诊断 |

### Get started · 安装入口

| 使用场景 | 入口 |
| --- | --- |
| 管理多台主机 | [无 AI 单机面板演练](https://tuxbuddy.github.io/deploy/guide/panel-recovery.html) · [常规安装](https://tuxbuddy.github.io/deploy/guide/quickstart.html) · [控制台指南](https://tuxbuddy.github.io/deploy/user-guide/) |
| 管理集群和工作负载 | [KuBuddy 0.6.6 隔离试用](https://tuxbuddy.github.io/kubuddy/guide/quickstart.html) · [同版安装和验收](https://tuxbuddy.github.io/kubuddy/guide/versions.html) · [切换验收](https://github.com/tuxbuddy/kubuddy-service/issues/149) |
| 查看应用、负责人和变更 | [Ark 内存示例](https://tuxbuddy.github.io/try/#ark) · [Ark CMDB](https://github.com/tuxbuddy/ark) · [接入 Manage](https://tuxbuddy.github.io/deploy/guide/architecture.html) |
| 独立运行 AI 或终端助手 | [验证 AI 服务启动](https://tuxbuddy.github.io/try/#ai) · [部署 AI 服务](https://github.com/tuxbuddy/deploy/tree/main/ai) · [AI 终端助手](https://github.com/tuxbuddy/ai-agent) |
| 排查单机性能 | [System Monitor](https://github.com/tuxbuddy/system-monitor) |

[仓库地图](docs/GOVERNANCE.md) · [组合发行清单](https://github.com/tuxbuddy/deploy/blob/main/release.yaml) · [交付与控制台分工](docs/RFCs/RFC-0003-product-repositories-console.md)

### Manage and Ark

Manage owns host operations, alert rules, notifications and incident handling. [Ark](docs/specs/2026-12-19-cmdb-ark-design.md) is the independently deployed CMDB in `tuxbuddy/ark`. It syncs hosts and environments from Manage. Users can view authorized ownership details and recent configuration changes in Manage. With Manage authorization enabled, Ark checks department membership on each request. Department members can view records and department admins can edit them. Both consoles support [Zeus sign-in and sign-out](docs/specs/2026-12-18-zeus-oidc-rollout-runbook.md) in the same browser.

Manage 负责主机管理、告警通知与处置。[Ark](docs/specs/2026-12-19-cmdb-ark-design.md) 是 TuxBuddy 组织内独立部署的轻量 CMDB，同步 Manage 主机与环境。启用后可在主机和告警中查看归属与变更。组合部署时，Ark 按 Manage 部门和角色实时授权，成员只读，部门管理员可维护本部门台账。两站支持 [Zeus 单点登录和同浏览器统一退出](docs/specs/2026-12-18-zeus-oidc-rollout-runbook.md)。

## Roadmap

[2027 项目家族规划](docs/plans/2027/README.md) · [90 天执行清单](docs/plans/2027/execution.md) · [第一阶段 P0 验收与试用限制](docs/plans/2027/p0-results.md) · [归属与终端验收、首次诊断试用](docs/plans/2027/a08-a09.md) · [第三阶段 P0 与 12 项门槛](docs/plans/2027/phase-c-p0.md) · [第三阶段 P1 样例与试点条件](docs/plans/2027/phase-c-p1.md) · [年度总议题 #36](https://github.com/tuxbuddy/TuxBuddy/issues/36)

| Phase | Scope | Status |
|---|---|---|
| **v0.2** | Kernel observability foundations — correctness, compatibility matrix, telemetry storage | 🟢 Now |
| **v0.4** | Deep system observability — CPU / memory / IO / network / hardware health | 🔵 Next |
| **v0.6** | Container & K8s system observation (read-only boundary) | ⚪ Planned |
| **v0.8** | AI-driven system diagnosis — professional agents, evidence chain | ⚪ Planned |
| **v1.0** | Production grade — accuracy, overhead, long-run, scale | ⚪ Planned |

[Roadmap](docs/ROADMAP.md) · [Architecture](docs/ARCHITECTURE.md) · [Asset ownership in Manage](docs/RFCs/RFC-0002-manage-ark.md)

## Brand & Mascot

The TuxBuddy mark is a minimal geometric take on **Tux, the Linux penguin**, drawn as a modern app icon (dark squircle, flat shapes).

- `assets/icon.svg` — brand icon master
- `assets/favicon.svg` — simplified small-size favicon
- `assets/tux-official.svg` — the classic Tux vector by [Larry Ewing](http://isc.tamu.edu/~lewing/linux/), re-illustrated by Garrett LeSage, refined by IFo Hancroft (CC0)

> Tux was created by Larry Ewing in GIMP, re-illustrated in vector by Garrett LeSage and IFo Hancroft (CC0). TuxBuddy is an independent open-source project, not affiliated with the Linux Foundation.

Design spec: [`docs/specs/2026-10-14-tuxbuddy-brand-design.md`](docs/specs/2026-10-14-tuxbuddy-brand-design.md)

## License

Code and content are released under the [Apache-2.0 License](LICENSE). The Tux artwork follows its own CC0 terms with the attribution above.
