# 跨产品协作设计评审稿

[回到整体规划](README.md)　·　[查看验证任务](execution.md)　·　[查阅证据](evidence.md)

**范围决策与接口提案**　[ADR-0003](../../ADRs/ADR-0003-product-scope.md) 已明确产品归属、写权限和独立交付。第 1 节保留最初的 L3 提议及其背景。下文接口、字段、交互和开关仍为 L2 评审输入，尚未启用。版本与回退实测见[第一阶段报告](p0-results.md)。

组织范围由 [TuxBuddy#36](https://github.com/tuxbuddy/TuxBuddy/issues/36) 记录。只读跳转在 [TuxBuddy#47](https://github.com/tuxbuddy/TuxBuddy/issues/47) 评审，单告警建议沿 [TuxBuddy#37](https://github.com/tuxbuddy/TuxBuddy/issues/37)，资产归属沿 [TuxBuddy#38](https://github.com/tuxbuddy/TuxBuddy/issues/38)。正式接口与状态以[组织 RFC 目录](../../RFCs/README.md)及通过评审的规范为准。

**各产品怎样识别同一用户**　[通用用户身份草案](../../RFCs/RFC-0005-user-identity.md)提出统一登录身份、分开管理会话与授权。已验证的签发者和主体用于识别账号，跨客户端标识不同时按经复核的组织内绑定核对。两端权限、退出投递、账号迁移和 [36 个对照样例](../../RFCs/examples/user-identity-v1.json)均须在产品适配层复验。

## 1. 组织级决策草案　L3

### 建议写入治理文档的文字

TuxBuddy 面向 Linux 和 Kubernetes 运维团队。Manage 负责 Linux 主机观测、诊断、受控执行与复测。它对 Kubernetes 的读取限于建立工作负载与主机证据的关系，不开放 Kubernetes 写入接口。KuBuddy 独立负责 Kubernetes 集群访问、工作负载管理、变更审批和审计。两者单独安装、独立升级，使用可选择的只读关联。Ark 维护业务归属和变更。TuxBuddy AI 解释获准的证据。诊断意见不能授予执行权限。

### 需要一次确认的影响

- [治理 第 2.1 节](https://github.com/tuxbuddy/TuxBuddy/blob/5bf845532ad2261755c21a693d9c5b3543547b27/docs/GOVERNANCE.md) 的集群管理限制仍约束 Manage。将 KuBuddy 作为独立产品线纳入家族需 L3 决议，再更新 [架构](https://github.com/tuxbuddy/TuxBuddy/blob/5bf845532ad2261755c21a693d9c5b3543547b27/docs/ARCHITECTURE.md)、[路线图](https://github.com/tuxbuddy/TuxBuddy/blob/5bf845532ad2261755c21a693d9c5b3543547b27/docs/ROADMAP.md)、仓库地图和官网。若维持原边界，保留 KuBuddy 独立交付与产品页，不启动跨产品功能。
- 现有 1.0 门槛 2 继续约束 Manage 的只读观测。KuBuddy 自身的管理、发布和权限测试单列。两者不能互相抵扣。任何改变组织发布范围的提议另行评审。
- [RFC-0002](https://github.com/tuxbuddy/TuxBuddy/blob/5bf845532ad2261755c21a693d9c5b3543547b27/docs/RFCs/RFC-0002-manage-ark.md) 已提及 KuBuddy，要求明确集群映射。维持 Ark 对业务关系的裁决权，不要求所有 Kubernetes 对象先进入 Ark 才能查询。
- 跨域关联本身不要求合并 Go 模块、应用会话、Chart、库表或 URL。KuBuddy 自身的版本迁移独立验收。新增能力按需配置，默认关闭。组织同意方向后，下列两项分别走 L2。审批只针对对应接口版本。

**建议决议记录**应保留参与角色、采用范围、限制、可撤回条件和复核日期。组织维护者负责 L3。每个接口由提供方和消费方共同评审，值班与发布人员分别确认可解释性和回退。

## 2. KuBuddy 与 Manage 的只读关联　L2 草案

交付分工　[绑定与受限引用](https://github.com/tuxbuddy/kubuddy-service/issues/150) · [Go 消费与双集群样例](https://github.com/tuxbuddy/kubuddy-sdk/issues/21) · [Manage 端重验](https://github.com/tuxbuddy/manage-service/issues/162) · [控制台往返](https://github.com/tuxbuddy/kubuddy-frontend/issues/120) · [十集群验证](https://github.com/tuxbuddy/deploy/issues/34)

**B05 复核**　[最新评审稿 RFC-0004](../../RFCs/RFC-0004-workload-host-evidence.md) 列出实测字段、绑定依据和双方撤权条件。暂缓试点，尚无获准版本。下文为最初提案。

### 2.1 能先复用什么

- Manage 现有资源类型包括 `linux.host`、`k8s.node`、`container.instance`。将授权项目内的 Agent UUID 用作稳定主机 ID。节点侧上报容器 ID 与可选 Pod UID，控制面记录 `pod.uid` 等字段。现有 `cluster_id` 指 Manage 环境，不能从这个数字推出 KuBuddy 集群 UID。[资源约定](https://github.com/tuxbuddy/manage-service/blob/5955289c521a869737aef60075b13b90aabf45c6/docs/RESOURCE_CONTRACT.md) · [上报结构](https://github.com/tuxbuddy/manage-service/blob/5955289c521a869737aef60075b13b90aabf45c6/internal/app/k8s/service.go) · [资源投影](https://github.com/tuxbuddy/manage-service/blob/5955289c521a869737aef60075b13b90aabf45c6/internal/app/resource/provider_k8s.go)
- KuBuddy Go SDK 的通用 `NewReader` 可读集群缓存，通用对象读取接口没有命名空间授权参数。限定工作负载时使用 `NewDeploymentObserver`。0.5.5 服务端按项查询，0.6.0 与 Go 0.10.0 的目标组合支持工作负载树、健康和事件查询。新版本缺少 UID 或根身份变化时应丢弃本次结果并重读。授权失败后不切换到普通机器身份。[旧接入指南](https://github.com/tuxbuddy/kubuddy-sdk/blob/4a536a1eccee65416d2ed9034261ade4f7b7df49/go/SERVICE_INTEGRATION.md) · [新接入指南](https://github.com/tuxbuddy/kubuddy-sdk/blob/a0ea9886f14705e0a98a2d6127b101b45c9b718f/go/SERVICE_INTEGRATION.md)
- `DeploymentObservation.Rollout.Pods` 的简表只有名称、就绪、镜像、重启等字段。需要 Pod UID 时使用独立的 `PodObservation` 等经授权的明细。这里的 `NodeName` 仅供显示，不能还原唯一的节点实例。观察结果并不提供运行时容器 ID，精确到容器的证据必须来自同一时段的节点采集。[简表](https://github.com/tuxbuddy/kubuddy-sdk/blob/a0ea9886f14705e0a98a2d6127b101b45c9b718f/go/rpc/observations.go) · [明细](https://github.com/tuxbuddy/kubuddy-sdk/blob/a0ea9886f14705e0a98a2d6127b101b45c9b718f/go/rpc/observer_resources.go)
- Kubernetes 允许对象删除后复用名称。按 UID 区分实例，沿 `ownerReferences` 核验 Deployment、ReplicaSet、Pod 归属。服务标签只能用于候选筛选。[对象身份](https://kubernetes.io/docs/concepts/overview/working-with-objects/names/) · [所有者引用](https://kubernetes.io/docs/concepts/overview/working-with-objects/owners-dependents/)

**切换 0.6.0 时的额外约束。** 按[控制台变更](https://github.com/tuxbuddy/kubuddy-frontend/pull/118)和[服务端安装设计](https://github.com/tuxbuddy/kubuddy-service/pull/147)验收同版本的新实例。重新导入的集群即使显示名称和 API 地址相同，也要按新来源和登记 UID 重新绑定。旧端生成的引用不得跨实例兑换，旧数据仍按当时的绑定检索并执行当前授权。新版[观察策略](https://github.com/tuxbuddy/kubuddy-service/blob/6459fe177c45d09d40652d82c8c74e4177e5ba1b/docs/deployment-observer.md)要求显式数组和资源范围。只查 Deployment 的授权无法同时证明某个 Pod 的身份。受限调用应先确认目标、允许资源种类、归属关系与数据时效，禁止扩大通用读权限弥补缺项。

### 2.2 只维护两种最小记录

| 记录 | 建议字段 | 维护者与失效条件 |
|---|---|---|
| 集群绑定 | `binding_id, revision, kubuddy_source, cluster_uid, manage_source, project_id, namespace_scope, host_scope_ref, valid_from, valid_to` | 双方管理员明确确认的映射。Manage 维护本侧项目和主机集合，KuBuddy 确认集群和命名空间。变更结束旧版本，禁止覆盖历史 |
| 证据关联 | `binding_id, revision, pod_uid, namespace, observed_at, received_at, host_uuid, container_id?, evidence_id, quality, reason?` | 由 Manage 在证据发生时保存。主机、Pod、容器分别声明可证明的粒度。迟到数据按事件时间查历史绑定，读取仍按当前权限 |

把 KuBuddy 内的 `cluster_uid` 与 `kubuddy_source` 成对使用。若纳管关系重建、集群重新导入、宿主从原集群迁移或绑定冲突，停止自动匹配，要求有审计记录的重新确认。一个业务部门可以对应多个工作负载范围。两个范围同时命中且无法唯一消歧就返回歧义。没有批准过的映射时，不根据 IP、显示名、主机标签或环境数字推断关系。

**实现前必须补的证据。** 目前的资源表描述现有实例。旧事件需要一份发生时的绑定和 UID 快照。第一轮用两个隔离集群产生带真值的测试数据，对比现有采集字段。若拿不到可信 UID 或时间，宁可限定为主机层展示。历史告警不得事后按当前主机清单重新拼接。

### 2.3 首版用户交互

1. 用户在 KuBuddy 选择具体 Pod 和事件窗口。KuBuddy 用当前会话核对工作负载范围，从已授权对象生成一个不含业务字段的短时记录编号。只允许跳到预先配置的 Manage 站点。
2. 浏览器打开 Manage。用户必须有自己的 Manage 会话。两边账号若不能建立可信对应，保留普通页面跳转，不自动显示对象。统一登录只帮助识别用户，不同步权限。[OIDC 对主体标识的定义](https://openid.net/specs/openid-connect-core-1_0.html#SubjectIDTypes)
3. Manage 服务端以专用、限用途的服务身份向 KuBuddy 兑换短时引用。KuBuddy 再次验证请求发起人、来源会话、目标站点、范围及有效期。若两个客户端采用不同的主体标识，通过已审核账号绑定确认，禁止按邮箱或同名账号合并。
4. Manage 取本地已授权项目范围，与批准过的集群绑定求交集。按发生时刻、Pod UID、主机和容器记录匹配原证据。页面只显示当前获准字段及来源，返回跳转重新验权。
5. 若后续要改工作负载，只提供返回 KuBuddy 的入口。跨产品请求不含变更动作、审批票据或集群凭据。主机变更仍由 Manage 创建任务。

**拟议的最小接口。** KuBuddy 在自己的用户会话下创建短时引用，Manage 经后端只读兑换。首版有效期建议 60 秒、限目标、一次使用，失败后从源页重发。浏览器通过受控表单传递引用，URL 不放登录令牌、集群凭据、主机 UUID 或事件正文。兑换只返回来源、绑定版本、授权范围内的对象 UID 和时间窗。不得把 `kubeconfig`、观察令牌或通用机器密钥交给浏览器或 Manage。若无法证明请求人与引用属于同一主体，本阶段只做离线联调。

**降级约定。** 调用超时即停止本次联动，不自动扩大权限、改走通用缓存或请求集群管理员凭据。对未授权用户统一为不可用，不暴露目标存在性。可见用户可区分未绑定、关联歧义、数据过期、能力未启用。可记录关联编号、结果、耗时和失败类别，不记录票据正文。

### 2.4 用户验收样例

假设两个集群各有 `prod/api-0`。第一个集群中 Pod P1 于 10:00 发生 IO 延迟，10:02 重建为 P2。旧样本于 10:04 才到达。P1 所属的 H1 既有有效绑定又有当时容器采样，P2 调度到了 H2。用户从旧告警进入时可看到 H1 的历史证据。即便 H2 现在负载很高，也不能替 P1 形成结论。

| 用例 | 预期行为 |
|---|---|
| 2 集群同名 Pod，均有映射 | 仅命中指定来源与集群的 Pod UID。对照集群零返回 |
| 旧 Pod 重建、名称复用 | 新旧 UID 分开。旧快照缺失则说明无法确认，不跳到当前同名 Pod |
| 同 Pod 内有多个容器或容器重启 | 能证明容器 ID 后再显示该实例的指标。无法区分时只展示可证明的粒度 |
| 节点换集群，旧样本延迟入库 | 按发生时的绑定版本定位，当前用户无历史权限时拒绝展示 |
| 缺 CRI、缺 UID、采集被截断、页不全 | 分别记录缺口和漏采，不把空值解释为健康 |
| 当前用户撤权、登录切换或引用已使用 | 不显示旧数据，重放不返回详情，必须从源站重新操作 |
| 部分副本不支持聚合 | 同一版本系列只启用双方都支持且实测通过的能力。新旧 API 世代分开部署。根 UID 不一致时丢弃事件并重查 |
| 服务不可用或用户未启用 | 隐藏可选入口或给出受限提示，原控制台操作不受阻 |

先按 [deploy#34](https://github.com/tuxbuddy/deploy/issues/34) 做两集群，发布前覆盖至少 10 个真实或仿真集群。每轮列明预期命中、正确、误归属、缺失、应拒绝、实际拒绝和越权展示数。误归属和越权展示必须为零，正例必须命中，预期缺失必须有原因。关闭功能时先停签并吊销未使用引用，再关入口和服务调用，保留受控审计与历史绑定。

## 3. 单条告警里的 AI 建议与人工复测　L2 草案

[本轮技术评审与反例](../../RFCs/RFC-0006-alert-advice.md)已整理为 RFC-0006。当前暂缓试点，下文保留最初提案。

交付分工　[输入和拒答样例](https://github.com/tuxbuddy/ai-service/issues/50) · [实际模型校准](https://github.com/tuxbuddy/ai-service/issues/20) · [请求与复测关联](https://github.com/tuxbuddy/manage-service/issues/161) · [建议与人工判断](https://github.com/tuxbuddy/manage-frontend/issues/41)

**对应 [TuxBuddy#37](https://github.com/tuxbuddy/TuxBuddy/issues/37)。建议先接受只读的、用户主动请求的试点范围。** 自动执行、自动判定根因成立、把模型回复改写成告警状态均不在本次提案内。

可直接复用 [告警与诊断联动](https://github.com/tuxbuddy/manage-service/blob/5955289c521a869737aef60075b13b90aabf45c6/internal/app/alert/linkage.go)、[复测对象校验](https://github.com/tuxbuddy/manage-service/blob/5955289c521a869737aef60075b13b90aabf45c6/internal/app/verify/target.go)、[AI 结构化结论](https://github.com/tuxbuddy/ai-service/blob/11e320e61cd313979e97bf9da2abbd93ff0f00b7/internal/diag/model/conclusion.go)和[故障案例](https://github.com/tuxbuddy/ai-service/blob/11e320e61cd313979e97bf9da2abbd93ff0f00b7/internal/app/incident/incident.go)。`case_ref` 已有 `alert:<id>` 的绑定语义，不能再拿它存一个含义不同的 AI 会话编号。诊断重试与复测重试也要分别编号。

### 3.1 流程与字段责任

```mermaid
sequenceDiagram
    participant U as 值班人
    participant M as Manage 控制面
    participant D as 诊断证据
    participant A as AI 服务
    U->>M: 查看当前告警及可提交数据
    M->>D: 按部门、资源、对象、尝试和窗口读取
    D-->>M: 有质量标识的最小证据
    M-->>U: 展示预览，允许删减
    alt 用户请求建议
        U->>M: 确认本次数据范围
        M->>M: 重新验权，锁定快照和幂等键
        M->>A: 脱敏现象、证据索引和时间窗
        A-->>M: 假设、支持、反证、缺口和只读检查
        M->>M: 校验引用和当前权限
        M-->>U: 展示可回查建议或证据不足
        U->>M: 采纳、驳回或补充原因
    else 无模型或用户跳过
        U->>M: 直接记录人工判断
    end
    U->>M: 记录处置完成时间，发起原对象复测
    M->>D: 读取新的完整观察窗
    D-->>M: 结果、样本量和原因
    M-->>U: 并列显示观测结果、告警状态与当时判断
```

| 字段组 | 来源与保存位置 | 约束 |
|---|---|---|
| `project_id, alert_instance_id, resource_id, target_label, target_value` | Manage 从授权后的告警实例解析 | 请求只允许指定告警、选择可见证据的子集。忽略客户端自报的资源和部门 |
| `diagnosis_task_id, diagnosis_attempt_id, evidence_set_id, observed_window` | Manage 为一次解释保留不可变索引 | 没有诊断任务时允许只查看人工证据，不能假造一次诊断尝试。为历史重试保留旧索引 |
| `evidence_id, source, kind, observed_at, ingested_at, unit, window, quality, reason` | 证据生产端和 Manage | 沿用质量值 `valid / stale / unsupported / error`。非有效项必须有原因。无效证据不能作肯定结论的唯一依据 |
| `request_id, ai_session_ref, advice_id, model_version, prompt_version` | Manage 记录请求与关联，AI 维护生成结果 | 模型会话内 `ev_001` 等局部编号映射回该快照的真实证据引用，禁止跨会话借用相同编号 |
| `claims[], supporting_ids[], opposing_ids[], missing[], next_checks[]` | 作为 `DiagnosisConclusion` 的可选扩展 | 每个实质判断逐条引用。证据不足返回 `blocked`，其余建议初始为 `unverified`。不得直接改变告警、任务或权限 |
| `feedback_id, decision, correction, actor, decided_at` | Manage 追加人工意见 | 采纳、驳回、补充、仍待确认分开。保留模型原始答复，人工改写另存。联系方式与密钥不进入模型输入 |
| `verification_task_id, verification_attempt_id, action_completed_at, verdict, reason` | Manage 复测域 | 关联明确的观察窗与对象。改善只说明观测量发生变化，不能自动证明模型所述根因成立 |

以上是逻辑字段。已有字段保持原名和语义，新增关联由可选表承载。对旧数据不能还原原始尝试时，展示“缺少历史依据”。模型原文、反馈和脱敏快照按部署方保留策略分别管理，原始证据过期时保留最小引用和过期原因。

### 3.2 建议的接口行为

- **预览。** 控制台先获取只读摘要、样本量、质量、拟提交字段和快照编号。此时不访问模型。默认不携带原始日志、终端内容、密钥、联系人和附件。必要的补充内容由用户明确选择并经脱敏。
- **发起。** 经 Manage 现有认证调用告警下的 `advice-requests` 子资源。幂等键与当前主体、项目、告警、诊断尝试、证据快照和输入摘要绑定。同键同参数返回原请求，同键内容不同返回冲突。未确认上游请求状态前不重复提交。模型超时保留请求状态，用户仍可手工复测。
- **读取与反馈。** 服务端验证当前用户可见的证据范围和引用有效性。无效引用不展示成可采信结论。意见追加到具体建议版本，修改记录保留前后关系。旧客户端忽略扩展字段，新客户端面对旧服务隐藏功能。
- **复测。** 复用现有验证任务。已有窗口是 `[baseline_at-window, baseline_at)` 和 `[verify_at, verify_at+window)`，默认约 15 分钟走完整个任务。新增约束是记录实际处理完成时间。若处理晚于预定后窗起点，原结果不得归功于此次处置，应安排新的可比较窗口，不能偷偷移动历史边界。[现有验证窗口](https://github.com/tuxbuddy/manage-service/blob/5955289c521a869737aef60075b13b90aabf45c6/internal/app/verify/verify.go)

### 3.3 一条可核对的演示记录

**以下为设计样例，数字是验收输入。** 09:50–10:00 同一容器的调度等待 P95 为 40 ms，所在主机 CPU 使用率为 38%。有效证据 E1 是等待直方图，E2 是对应容器 CPU 节流样本，E3 为主机负载。E3 削弱“整个主机持续饱和”的解释。缺少变更记录时，模型只能建议检查配额与并发的关系，不能断言某次发布导致故障。

值班人补充应用并发调整记录，10:03 完成处理。已约定后窗为 10:05–10:15，新样本完整，等待 P95 为 16 ms。按下降方向计算 `(40−16)/40 = 60%`，达到样例设定的 30% 改善阈值。若持续告警阈值为 10 ms，该指标仍越界，复测改善和告警仍在可以同时成立。若后窗无有效样本则返回 `inconclusive`，不产生改善百分比。

| 必测反例 | 期望结果 |
|---|---|
| 全部证据过期，或新旧证据冲突 | 保留原始时间和冲突项，列出缺失检查。没有充分依据时拒绝归因 |
| 跨部门读取或生成期间权限被撤销 | 请求前与展示前分别验权，结果不进入无权用户的会话、缓存或导出 |
| 主机迁移或容器重建 | 旧快照不得带到新部门。不同实例不得补足原对象后窗 |
| 双击、超时重发、同键换参数 | 相同输入只对应一次有效生成记录，修改输入须新建请求 |
| 模型超时或未安装 | 原告警、人工记录、复测、关闭都可用，不把超时记为诊断成功 |

**停止条件。** 发生跨范围披露、模型直接生成可执行任务、无效引用被标为已核验或无样本报恢复，立即关闭建议入口并审查影响。停用后不提交新请求，取消未发送任务，已发请求的迟到结果禁止自动展示。保留授权可见的历史判断和复测，不删除原告警。

### 3.4 如何做第一轮真实评测

从 CPU 配额节流、OOM 和存储写延迟各选可复现正例与证据不足反例。沿用同一故障 ID，记录模型版本、提示词版本、输入证据集合和运行条件，隐藏标准答案。每组同时保留无 AI 人工判断，用于核对到首条有效证据的时间、误判类型、人工修订和实际复测。逐条给出分子和分母。

- 根因命中只统计有独立真值的正例，超时与拒答同时计入请求结果。反例另报错误肯定与合理拒答。
- 有效引用率按“可见、同对象、同窗口且支持结论的引用数 ÷ 引用总数”计算。另报应引用而没有引用的结论数。无引用不能直接报 100%。
- 高危动作审批覆盖率用实际高危动作计分母。只读试点没有执行样本时记未测。端到端演练按发现、定位、采集、分析、规划、审批、执行、验证分别留证。

### 3.5 Ark 和个人终端的复核清单

交付分工　[归属质量与撤回](https://github.com/tuxbuddy/ark/issues/5) · [个人会话清理](https://github.com/tuxbuddy/ai-agent/issues/19)

这两类已有集成应与告警建议分开验证。保留 [RFC-0002](https://github.com/tuxbuddy/TuxBuddy/blob/5bf845532ad2261755c21a693d9c5b3543547b27/docs/RFCs/RFC-0002-manage-ark.md) 的六种结果。只有授权范围内、足够新的 `linked` 摘要才进入可选预览。若业务字段敏感，预览只保留业务标识和相对时间。

| 结果 | 给值班人的解释 | 验收动作 |
|---|---|---|
| `disabled` | 未配置 Ark | 不调用 Ark，原告警与复测照常工作 |
| `linked` | 主机已匹配，应用、负责人分别展示 | 只有主机匹配时不可补造负责人。撤回归属后从详情和导出消失 |
| `unlinked` | 最近一次成功同步未找到对应主机 | 先核对来源和同步记录，不显示为“没有业务影响” |
| `restricted` | 当前范围不足 | 移除旧摘要，不透露其他项目记录 |
| `stale` | 已过新鲜度阈值 | 显示最近成功时间，不能据此自动通知旧负责人 |
| `unavailable` | 暂时无法查询 | 超时后保留原详情和手工入口。切换部门或用户后丢弃迟到结果 |

**个人终端的退出测试。** 在[部署说明](https://github.com/tuxbuddy/deploy/blob/744ee28e35e39a1cab955609bb5b703f7e6b5119/ai-agent/README.md)限定的隔离环境内，用授权的个人账号查询两组不同权限的主机。确认当前会话只返回可见项目、第二位用户无法沿用前一位的结果。按 [deploy#56](https://github.com/tuxbuddy/deploy/pull/56) 分开模拟短时读取失败和明确的权限拒绝。前者只允许在总预算内重试只读调用，后者直接返回。登录、任务创建、命令与清理不因读重试而重复。正常退出、超时退出和取消后各核对一次会话清理和任务归属。Ark 的项目同步凭据不得进入个人终端。

## 4. 两项试点共用的退出规则

试点开关按产品、部署和部门分别控制。启用前保存当前能力表、配置摘要和回退步骤。先验证无集成时的基础路径，再验证单个开关、组合开关、撤权、组件停机和版本回退。出现安全或归属错误时停止对应入口。外部依赖异常不改变告警状态，也不自动触发其他执行通道。发布记录应写明适用版本、实测环境、未跑项、数据保留时间和升级责任人。
