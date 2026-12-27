# ADR-0003　KuBuddy 独立交付，Manage 保持集群只读观测

- 状态：Accepted
- 日期：2026-12-27
- 决策层级：L3（产品范围与写权限）
- 关联：[年度规划 A01](https://github.com/tuxbuddy/TuxBuddy/issues/36) · [原有只读边界](https://github.com/tuxbuddy/TuxBuddy/issues/9) · [规划](../plans/2027/README.md) · [兼容规则](../COMPATIBILITY.md)

> **仓名补记**　下文保留决策时的仓名。原 kubuddy-service、kubuddy-frontend、kubuddy-sdk 现为 ku-service、ku-frontend、ku-sdk。安装站由 ku 仓维护，见[仓库地图](../GOVERNANCE.md)。

## 背景

组织已维护 KuBuddy 的服务端、控制台和 SDK。原治理表将 Kubernetes 管理列为范围外，未说明独立的 KuBuddy 与主机控制面各自能做什么。把两套权限合并会使主机可见性与集群授权相互混淆。

## 决策

按 2027 规划分阶段采纳。三个 KuBuddy 仓纳入组织产品地图。两边独立安装、登录、授权、升级、回退和审计。**本轮只落实归属、写权限和交付边界。跨产品接口的启用继续暂缓。**

| 责任角色与仓库 | 可写范围与裁决方 | 停用或失败时 |
|---|---|---|
| Manage 维护者 · manage-service、manage-frontend | 主机、部门、告警、运维任务与复测。控制面负责审批与审计，控制台按当前用户权限展示 | 无集群和 AI 接入时保留原告警、诊断与复测。禁止存放集群管理凭据 |
| 节点与插件维护者 · manage-agent、manage-plugins | 宿主管理插件生命周期、节点策略与回执，插件只执行已启用的能力。节点保留拒绝权 | 关闭插件后停止相应采集，缺测保留原因，不扩大权限 |
| KuBuddy 维护者 · kubuddy-service、kubuddy-frontend、kubuddy-sdk | 集群内的写操作、变更计划与审批归服务端。Web 和 SDK 按各自授权访问，不能用主机身份批准集群变更 | 关闭关联入口，分别核对未完成任务。回切数据库不会撤销已执行的集群变更 |
| 资产维护者 · ark | 应用、人工归属、关系与变更。Manage 仅向有权用户展示摘要 | 关闭后停止查询，主机原流程保留。业务归属不授予运维权限 |
| AI 维护者 · ai-service、ai-agent | 在获准范围内解读证据，个人终端使用个人会话。受管动作仍由所属产品审批 | 关闭后保留人工判断和复测，退出时清理会话 |
| 交付和组织维护者 · deploy、tuxbuddy.github.io、TuxBuddy | 组合清单、安装入口、规范、兼容与决议。各仓维护者仍负责自身发版 | 保留上次可复验的入口与已发布标签，未核实组合不作支持承诺 |

## 备选方案

仅在首页互放链接，安装成本最低，但无法判定同名工作负载与历史证据的归属。合并控制台、会话与数据库会放大升级和撤权影响。采用独立产品和按需评审的只读关联，代价是双方必须独立验证身份、时间窗口和退出行为。

## 后果与复核

1. [集群关联 #47](https://github.com/tuxbuddy/TuxBuddy/issues/47)、[单告警 AI #37](https://github.com/tuxbuddy/TuxBuddy/issues/37) 与 [Ark #38](https://github.com/tuxbuddy/TuxBuddy/issues/38) 分别记录 L2 结论。新联动在批准和授权反例通过前关闭。已有试运行范围不扩大。发现串项目或错绑时立即停止相应关联。
2. 组织兼容规则适用于加入后的跨仓契约。KuBuddy 0.6.0 只按同代新装验收。保留旧实例及旧 Go 消费方，不混用新旧库、令牌或 API。没有批准跳过适配与兼容窗口。以新旧并行替代适配层、下线旧版或宣称就地升级，均须先按[破坏性变更流程](../COMPATIBILITY.md#5-破坏性变更流程)另行评审。
3. 维护角色按[仓库地图](../GOVERNANCE.md)执行。组织维护者在采纳后第 30 天结合 [A04](https://github.com/tuxbuddy/ku-service/issues/149)、[A05](https://github.com/tuxbuddy/ku-frontend/issues/119) 和 [A11](https://github.com/tuxbuddy/tuxbuddy.github.io/issues/4) 复核，或在首次跨产品试点前提前复核。未通过的部分继续独立交付。产品归属不改变许可证和分发权限。
