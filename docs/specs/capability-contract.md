# Capability Contract（能力声明与权限约束规范）

- 契约版本：v0（草案 Draft）
- 状态：字段级骨架 + 语义约束 + 能力登记表（§9 附录 A），待评审（部分能力目录已存在于 ai-service 与 system-monitor 的 MCP 工具面）
- 来源：组织级评审四套契约（tuxbuddy/TuxBuddy#3）· 实现追踪：[manage-agent#6](https://github.com/TuxBuddy/manage-agent/issues/6)、[manage-agent#29](https://github.com/TuxBuddy/manage-agent/issues/29)、[manage-service#9](https://github.com/TuxBuddy/manage-service/issues/9)
- 规范只定义接口与语义，不规定实现方式。

## 1. 范围

为 **Agent、插件、MCP 工具、控制面业务工具**定义机器可读的能力声明（能做什么、多危险、要不要审批），以及能力的发现、裁决与绑定语义。

现状：ai-service `GET /tools` 已输出工具目录（kind / read_only / needs_confirm）；system-monitor MCP 默认只读、写操作需 `--mcp-policy=confirm|trusted`、L3 动作需一次性审批凭证并落审计 jsonl；manage-agent 插件 manifest 尚无版本协商与能力声明（manage-agent#6）；节点侧无本地策略拒绝权（manage-agent#29，与组织不变量相反，需纠正）。

## 2. 能力声明（示意，来源 manage-agent#6）

```yaml
capability:
  name: linux.process.signal
  version: v1                       # 能力自身版本
  contract_version: v0              # 本契约版本
  provider: system-monitor          # 提供方（插件/服务/工具实现）
  risk_level: high                  # low | medium | high
  read_only: false
  approval_required: true
  requirements:
    os: linux
    privileges: [CAP_KILL]
  supports:
    dry_run: true
    idempotency: false
    verification: true              # 提供执行后验证手段
```

## 3. 关键语义约束

1. **先声明、后使用**：能力必须以机器可读清单暴露（插件 manifest、`GET /tools` 目录、MCP 工具面）；未声明的能力不可被发现、不可被调用。
2. **版本协商**：宿主与插件（或服务与调用方）协商契约/能力版本；不兼容时明确拒绝加载/调用，不做"尽力而为"（manage-agent#6）。
3. **风险分级与审批**：`risk_level` + `read_only` + `approval_required` 决定调用路径——只读能力可直连；高危能力必须绑定一次性审批凭证并全程审计（参照 system-monitor 的 mcp-approve 与审计 jsonl；diagnostic 类任务默认要求审批，manage-service#9 §4）。
4. **节点本地策略优先**（manage-agent#29，组织不变量 ARCHITECTURE.md §4.2）：
   - 能力最终可执行性 = 控制面策略 ∩ 节点本地策略；控制面可收紧、不可放宽本地策略；
   - `approval_required` 由两侧共同裁决；
   - 超出本地策略的动作用 `DENIED_BY_LOCAL_POLICY` 回执，与 `FAILED`/`CANCELED` 区分（对应 [task-contract.md](./task-contract.md) 状态语义）。
5. **白名单模板**：诊断/采集类能力只暴露预定义模板（如 `sched_offcpu` / `cpu_profile` / `blockio_slow` / `net_path`），禁止任意 BPF 字节码或 shell 下发（manage-service#9 §1）。
6. **诚实披露**：`supports` 声明的能力特性必须真实实现；无验证手段的能力不得声明 `verification: true`（与 Evidence Contract 的"不伪造"原则同源）。

## 4. 能力发现

- 节点/插件能力：经心跳/注册或能力上报暴露给控制面，控制面聚合后供 AI 平面查询；
- 服务/工具能力：`GET /tools` 类目录 + MCP 工具面，带 kind / read_only / needs_confirm；
- 发现结果必须标注来源与版本，供审计还原"当时看到的能力"。

## 5. 审批凭证绑定

- 一次性审批凭证绑定到**具体能力的具体参数**（task 的 params 全量哈希）；参数变更即失效，凭证一次性消费、有 TTL（沿用 system-monitor mcp-approve 与 manage-service HMAC 确认令牌的既有语义）；
- 审批记录与执行记录、验证结果通过 `task_id` 关联（[task-contract.md](./task-contract.md)）。

## 6. 兼容策略

- 契约带 `contract_version` 与能力自身 `version`；字段只增不删，`risk_level` 语义调整走 RFC。
- MCP 工具面同步不变量：工具清单的多处登记（实现代码、策略层、SKILL.md、README）必须一致（system-monitor #39 §4 的既有约定，推广到组织级）。

## 7. 实现追踪（双向）

| 仓库/issue | 内容 | 状态 |
| --- | --- | --- |
| [manage-agent#6](https://github.com/TuxBuddy/manage-agent/issues/6) | 插件 SDK 版本化与能力协商（§2 声明格式） | **已落地**（已关闭） |
| [manage-agent#29](https://github.com/TuxBuddy/manage-agent/issues/29) | 节点本地策略引擎 + DENIED_BY_LOCAL_POLICY | **已落地**（已关闭） |
| [manage-service#9](https://github.com/TuxBuddy/manage-service/issues/9) | 诊断能力的白名单模板、风险标记与审批 | **已落地**（已关闭） |
| [manage-service#4](https://github.com/TuxBuddy/manage-service/issues/4) | 控制面以业务工具形式向 ai-service 暴露能力 | **已落地**（已关闭） |
| [manage-service#40](https://github.com/TuxBuddy/manage-service/issues/40) | K8s 只读资源 Provider（`k8s.node` / `container.instance`，`read_only` 声明） | **已落地**（已关闭，§9.1） |
| [manage-agent#64](https://github.com/TuxBuddy/manage-agent/issues/64) | 插件探针级能力清单（`probes[]` 的 `capability` / `risk_level` / `approval_required`） | **已落地**（已关闭，§9.2） |
| [manage-service#59](https://github.com/TuxBuddy/manage-service/issues/59) | `/resource-providers` 补 `risk_level` / `approval_required`（§9.1 三字段机器可读背书） | **已落地**（已关闭，§9.1） |
| ai-service（已实现） | `GET /tools` 目录（kind/read_only/needs_confirm）+ user_confirm 工具确认流 | 已具备 |
| system-monitor（已实现） | MCP 33 工具 + mcp-policy 分级 + mcp-approve 一次性凭证 + 审计 jsonl | 已具备 |

## 8. 开放问题

- 能力清单登记表（§9 附录 A）的维护责任与更新时机（建议：能力变更随实现 PR 同步更新对应行，登记表行必须指向实现侧机器可读真相源）；
- ai-service 的 needs_confirm 与本契约 approval_required/risk_level 的字段映射；
- 审批凭证的跨仓格式统一（控制面签发、节点校验）。

## 9. 附录 A：能力登记表（机器可读）

本表是**组织级能力登记表**：跨仓汇总「能力名 → 提供方 → 风险与审批 → 机器可读真相源」。
字段与 §2 声明格式一致，且每行**必须指向一个实现侧的机器可读真相源**（插件 manifest、
控制面目录端点、业务工具注册表），使契约与实现的漂移可被发现。

> **登记纪律**（与 Evidence Contract §4 同源）：只登记**实现已产出**的条目——契约不先于实现
> 对外承诺能力。实现侧的逐条明细（探针级能力、工具级目录）留在各自真相源，本表只做跨仓
> 映射、不重复枚举，避免两处漂移。

### 9.1 控制面资源 Provider 能力

控制面资源 Provider 目录（`GET /api/v1/resource-providers`）逐条给出能力声明：
`read_only` / `risk_level` / `approval_required` 三项都由 Provider 自己声明，
注册期校验——**缺字段即拒绝注册，控制面不猜默认值**
（[manage-service#59](https://github.com/TuxBuddy/manage-service/issues/59)）。

| 能力名（登记键） | 提供方 | 形态 | read_only | risk_level | approval_required | 机器可读真相源 |
| --- | --- | --- | --- | --- | --- | --- |
| `agents` | manage-service | 控制面资源 Provider，产出 kinds `linux.host`（纯 agents 表 DB 读，无写、无特权调用） | `true` | `low` | `false` | `GET /api/v1/resource-providers` |
| `k8s` | manage-agent（节点侧采集）+ manage-service（控制面查询） | 控制面资源 Provider，产出 kinds `k8s.node` / `container.instance` | `true` | `low` | `false` | `GET /api/v1/resource-providers` → `{name:"k8s", source:"k8s", kinds:[...], read_only:true, risk_level:"low", approval_required:false}`；节点侧 `manage-agent/internal/k8sreport` |

**Kubernetes 只读观测边界**：K8s 只做系统观测、接入一律只读
（[ARCHITECTURE.md](../ARCHITECTURE.md) §4、[TuxBuddy#9](https://github.com/TuxBuddy/TuxBuddy/issues/9)）。
此前该边界**只存在于文字**（ARCHITECTURE.md / ROADMAP.md），本表是它在本契约里的机器可读登记。

- **写操作面不存在**：Provider 契约结构性只有 `List` / `Get`，控制面无任何 k8s 写路由
  （manage-service#40 判据 3）；
- **凭据边界**：凭据只在节点侧读取（本地 CRI socket；Node API 用节点侧凭据文件），
  控制面零 kubeconfig，上报负载不含任何凭据字段（manage-service#40 判据 2）；
- **读不到 ≠ 不存在**：CRI socket 缺失或 Node API 未配置时产出结构化 `unsupported` 与稳定
  原因码（`cri_socket_not_found` / `cri_unavailable` / `node_api_not_configured` /
  `node_api_fetch_failed`），不静默缺席，`k8s.node` 行照常产出（状态标 unsupported）。

> **实现侧已补齐（2026-12-14，[manage-service#59](https://github.com/TuxBuddy/manage-service/issues/59)）**：
> `risk_level` 与 `approval_required` 已随 `/resource-providers` 响应体逐条暴露，本表三字段
> 全部由机器可读真相源背书（原「待补」说明随之关闭）。

### 9.2 插件能力（已实现，字段齐备）

| 能力名（登记键） | 提供方 | 形态 | read_only | risk_level | approval_required | 机器可读真相源 |
| --- | --- | --- | --- | --- | --- | --- |
| `linux.disk.health.read` | manage-agent | 插件 manifest | `true` | `low` | `false` | `manage-plugins/disk-health/disk_health.yml` |
| `linux.ebpf.sensor` | manage-agent | 插件 manifest（插件级聚合，取探针风险上界） | `true` | `high` | `true` | `manage-plugins/ebpf-sensor/ebpf_sensor.yml` |

探针级能力（`ebpf.sched` / `ebpf.blockio` / `ebpf.net` / `ebpf.oom` / `ebpf.reclaim` /
`ebpf.vfs` / `ebpf.irq` / …）逐条登记在 `ebpf_sensor.yml` 的 `probes[]`，字段与本表
同名同义，并与控制面 `required_capability` 同一命名空间（manage-agent#64）。
**本表只登记插件级聚合能力，不重复枚举探针级明细。**

### 9.3 字段尚未对齐的目录（待 §8 问题②收敛）

以下目录已机器可读，但字段名与本契约不一致，**暂不并入本表**，避免造成「已对齐」的错觉：

| 目录 | 提供方 | 现有字段 | 与本契约的差异 |
| --- | --- | --- | --- |
| 业务工具注册表（`GET /biztools`，`manage_*` 前缀） | manage-service | `permission` / `risk` | `risk` ≠ `risk_level`（枚举口径不同）；无 `read_only` / `approval_required` |
| `GET /tools` 工具目录 | ai-service | `kind` / `read_only` / `needs_confirm` | `needs_confirm` ↔ `approval_required` 映射未定（§8 问题②） |
| MCP 工具面 + `mcp-policy` 分级 | system-monitor | policy 档位 + 一次性审批凭证 | 走策略层而非能力声明，见 §7「已具备」行 |

这几处是**工具目录**而非能力声明；其分级与审批由各自策略层裁决。字段映射收敛后
再并入本表，本表不猜测性对齐。
