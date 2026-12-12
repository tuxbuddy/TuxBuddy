# Task Contract（统一任务生命周期规范）

- 契约版本：v0（草案 Draft）
- 状态：字段级骨架 + 语义约束，待评审
- 来源：组织级评审四套契约（tuxbuddy/TuxBuddy#3）· 实现追踪：[manage-service#3](https://github.com/TuxBuddy/manage-service/issues/3)、[manage-service#9](https://github.com/TuxBuddy/manage-service/issues/9)、[manage-agent#3](https://github.com/TuxBuddy/manage-agent/issues/3)
- 规范只定义接口与语义，不规定实现方式。

## 1. 范围

为**所有运维动作**（远程命令、运维任务、仓库同步/发布/分发、远程诊断、配置下发、升级）定义统一的生命周期、状态机与可靠性语义。

现状问题：manage-service 内命令（`internal/app/command/`）、运维（`internal/app/ops/`）、仓库（`internal/app/repository/`）三套执行语义各自维护状态机与超时重试；节点侧缺结果持久化（manage-agent#3）。关键语义缺口：**控制面超时 ≠ 节点实际执行失败**。

## 2. 统一状态机

```
             ┌──────────┐   claim/lease   ┌────────────────┐   start    ┌─────────┐
  create ──► │ Pending  │ ──────────────► │ Claimed/Leased │ ─────────► │ Running │
             └──────────┘                 └───────┬────────┘            └────┬────┘
                  │ 租约超时 requeue               │ 取消                      │
                  ▼                              ▼                           ▼
             Pending（重入队）               Canceled ◄──────────── 取消请求 ────┘
                                                                              │
                                            ┌──────────────┬──────────┬───────┴─────┐
                                            ▼              ▼          ▼             ▼
                                        Succeeded       Failed    Timeout*      Unknown
                                                                          │ 对账（Reconcile）
                                                          ┌───────────────┼───────────────┐
                                                          ▼               ▼               ▼
                                                      Succeeded         Failed        Unknown（保持）
```

- \* 旧协议/旧实现的 `Timeout` 语义经 Legacy Adapter 映射；新统一视图推荐以 `Unknown` + 显式 `Reconcile` 表达"结果未知"。
- `Unknown` 的含义：控制面丢失了与执行的关联（超时、断链、租约过期），节点侧结果可能成功、失败或未执行。
- 状态机不定义节点内部执行细节（进程组清理、探针卸载等由执行方实现，但必须在回执中可观察）。

## 3. 关键语义约束

1. **对账优先于重试**：可能产生副作用的任务，重试前必须先执行 Reconcile（查询节点侧实际状态）；对账确认已完成时收敛为 `Succeeded`，禁止盲目重放。
2. **幂等三元组**：所有任务携带 `task_id`（业务幂等键）、`attempt_id`（尝试序号）、`fencing_token`（栅栏令牌，防僵尸执行者回写）；节点侧按三元组去重（与 manage-agent#3 的 Outbox 配套）。
3. **租约语义**：Claimed/Leased 状态有租约；租约过期自动 requeue 回 Pending；取消或租约过期时，执行方必须停止动作并做清理（如诊断探针卸载，manage-service#9 §2），回执含实际运行时长与清理确认。
4. **审批绑定**：需审批的任务在 Pending 前挂 `approval_ref`（一次性审批凭证），凭证与具体执行参数绑定（见 [capability-contract.md](./capability-contract.md) §5），参数变更即失效。
5. **目标寻址**：任务目标为 `resource_id`（可附带 agent_id）；见 [resource-contract.md](./resource-contract.md)。
6. **结果与制品**：小型结构化结果内联回执（有输出字节上限）；大制品（火焰图、profile）走分片上传，结果中引用 `artifact_ref` + sha256 + TTL（manage-service#9 §3）。

## 4. 任务对象字段（示意）

```yaml
task:
  task_id: task_01example
  attempt_id: 1
  fencing_token: f-001
  contract_version: v0
  kind: command | ops | repository | diagnostic | config | upgrade
  target:
    resource_id: res_01example
    agent_id: agent_001        # 冗余，供通道寻址
  capability:                  # 引用 Capability Contract 声明
    name: linux.process.signal
    risk_level: high
  approval_ref: appr_01example # 无需审批的任务省略
  params: { }                  # 与审批绑定的执行参数
  constraints:
    ttl_sec: 60                # 诊断类默认 60s，上限可配
    timeout_sec: 300
    max_output_bytes: 262144
  state: Pending | Claimed | Running | Succeeded | Failed | Canceled | Unknown
  result:
    exit_code: 0
    output_ref: | stdout（截断内联）
    artifact_ref: { sha256, ttl }
    reconciled: false
  observed_at / created_at / started_at / finished_at
```

## 5. 兼容策略

- 契约带 `contract_version`；状态枚举只增不删，新增终态走 RFC。
- 旧三套语义（command/ops/repository）并入统一 Task Domain 时保留旧 API 经 Legacy Adapter 映射，不要求一次性重写（manage-service#3 §4）；旧 TCP 客户端行为保持兼容。

## 6. 实现追踪（双向）

| 仓库/issue | 内容 | 状态 |
| --- | --- | --- |
| [manage-service#3](https://github.com/TuxBuddy/manage-service/issues/3) | Task Domain 统一 + Unknown 状态 + 对账语义 | 规划中（P0） |
| [manage-service#9](https://github.com/TuxBuddy/manage-service/issues/9) | 远程诊断任务（TTL、白名单模板、取消即卸载、制品回传） | 规划中 |
| [manage-service#1](https://github.com/TuxBuddy/manage-service/issues/1) | 仓库任务改数据库租约 + Fencing Token | 规划中（P0） |
| [manage-agent#3](https://github.com/TuxBuddy/manage-agent/issues/3) | 节点侧结果持久化 Outbox、断线补发、幂等去重 | 规划中（P0） |
| [manage-agent#28](https://github.com/TuxBuddy/manage-agent/issues/28) | 声明式 Reconcile（配置与任务） | 规划中 |

## 7. 开放问题

- Unknown 状态的自动对账策略（何时触发、谁触发、对账超时归态）；
- 跨任务依赖/编排（工作流）是否进入本契约（当前结论：暂不，由调用方编排）；
- 诊断任务的模板白名单登记表归属（建议挂 Capability Contract 附录）。
