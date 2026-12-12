# Capability Contract（能力声明与权限约束规范）

- 契约版本：v0（草案 Draft）
- 状态：字段级骨架 + 语义约束，待评审（部分能力目录已存在于 ai-service 与 system-monitor 的 MCP 工具面）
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
| [manage-agent#6](https://github.com/TuxBuddy/manage-agent/issues/6) | 插件 SDK 版本化与能力协商（§2 声明格式） | 规划中 |
| [manage-agent#29](https://github.com/TuxBuddy/manage-agent/issues/29) | 节点本地策略引擎 + DENIED_BY_LOCAL_POLICY | 规划中（P0） |
| [manage-service#9](https://github.com/TuxBuddy/manage-service/issues/9) | 诊断能力的白名单模板、风险标记与审批 | 规划中 |
| [manage-service#4](https://github.com/TuxBuddy/manage-service/issues/4) | 控制面以业务工具形式向 ai-service 暴露能力 | 规划中（P0） |
| ai-service（已实现） | `GET /tools` 目录（kind/read_only/needs_confirm）+ user_confirm 工具确认流 | 已具备 |
| system-monitor（已实现） | MCP 33 工具 + mcp-policy 分级 + mcp-approve 一次性凭证 + 审计 jsonl | 已具备 |

## 8. 开放问题

- 能力清单的登记表归属（建议本规范附录维护 `name` → provider 映射，评审后建立）；
- ai-service 的 needs_confirm 与本契约 approval_required/risk_level 的字段映射；
- 审批凭证的跨仓格式统一（控制面签发、节点校验）。
