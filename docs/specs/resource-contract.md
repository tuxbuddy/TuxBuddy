# Resource Contract（统一资源身份规范）

- 契约版本：v0（草案 Draft）
- 状态：字段级骨架 + 语义约束，待评审
- 来源：组织级评审四套契约（tuxbuddy/TuxBuddy#3）· 实现追踪：[manage-service#6](https://github.com/TuxBuddy/manage-service/issues/6)
- 规范只定义接口与语义，不规定实现方式。

## 1. 范围

为主机、节点、Pod、容器、进程、cgroup、网络接口等资源定义**统一、稳定的身份**，使任务、指标、证据、事件、审计都能挂在同一个标识上。

现状问题：manage-service 资产模型以主机为中心，IP 承担主标识（`internal/app/instance/`）；遥测按 `agent_id + ip` 落库（manage-service#8 §4）。在多集群、混合云、容器网络、重复内网网段场景下，IP 既不稳定也不唯一。

## 2. 资源对象（示意）

```yaml
resource:
  id: res_01example          # 全局稳定 ID，一经分配永不变更、永不复用
  contract_version: v0       # 契约版本
  tenant_id: tenant_001
  project_id: prod
  region_id: studio
  cluster_id: cluster_01     # 非集群资源可省略
  kind: linux.host           # 见 §3 kind 清单
  identity:                  # 供人读与对账的标识属性
    agent_id: agent_001      # kind=linux.host 时关联节点代理
    hostname: node-01
  labels:                    # 自由标签（查询用，不参与身份）
    arch: arm64
    os: ubuntu
    environment: production
  attributes:                # 可变属性，IP 在此，只是属性
    primary_ip: 10.0.0.11
    mac: aa:bb:cc:dd:ee:01
```

## 3. 关键语义约束

1. **稳定 `resource_id`**：IP / MAC / hostname 都是属性或 identity 线索，不作为主标识；IP 变更不得影响历史任务、证据、事件的引用完整性。
2. **kind 清单与扩展规则**：
   - 首批：`linux.host`、`linux.process`、`linux.cgroup`、`k8s.cluster`、`k8s.node`、`k8s.pod`、`network.interface`、`container.instance`（来源 manage-service#6）；
   - 新增 kind 走组织级评审：命名 `<domain>.<type>`，必须在对应实现仓有承载模型后方可登记；kind 登记表维护在本规范附录（评审后补充）。
3. **层级关系**：资源可声明 parent（如 pod → k8s.node → k8s.cluster；process → cgroup → linux.host），归因与聚合沿 parent 链。
4. **与 agent_id 的关系**：`agent_id` 是"采集/执行通道"标识，`resource_id` 是"被管对象"标识；一台主机更换 agent（重装、迁移脚本原地升级）不改变 `resource_id`。
5. **引用完整性**：Task、Evidence、事件、审计记录一律引用 `resource_id`；旧接口的 ip/hostname 参数保留但标记为查询条件。

## 4. 兼容策略

- 契约带 `contract_version`；v0 → v1 的破坏性变更（改字段语义、删必填字段）走 RFC（COMPATIBILITY.md §5）。
- 迁移期：控制面提供旧接口（agent_id/ip）到 `resource_id` 的映射与查询；事件与遥测逐步从 `agent_id + ip` 过渡（manage-service#8 §4）。

## 5. 实现追踪（双向）

| 仓库/issue | 内容 | 状态 |
| --- | --- | --- |
| [manage-service#6](https://github.com/TuxBuddy/manage-service/issues/6) | 通用资源模型落地：稳定 resource_id 替代主机 IP 主标识 | **已落地**（已关闭） |
| [manage-service#8](https://github.com/TuxBuddy/manage-service/issues/8) | 遥测/事件从 agent_id+ip 过渡到 resource_id | **已落地**（已关闭） |
| [manage-service#9](https://github.com/TuxBuddy/manage-service/issues/9) | 诊断任务目标支持 agent_id / resource_id 双寻址 | **已落地**（已关闭） |
| [manage-agent#15](https://github.com/TuxBuddy/manage-agent/issues/15) | 容器/Pod 元数据关联，为 k8s.pod / container.instance 提供数据 | **已落地**（已关闭） |

## 6. 开放问题

- `id` 的编码格式（ULID/UUIDv7）与生成方（控制面集中生成）；
- 多控制面/区域场景下 id 的全局唯一性保证；
- k8s 资源的 id 与集群内 UID 的映射策略（依赖 manage-service#7 Provider 机制）。
