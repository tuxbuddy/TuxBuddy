# TuxBuddy 组织安全（SECURITY）

> 状态：生效中 · 最后核对：2026-12-13

本文定义组织级的安全报告渠道、响应目标、信任模型与已知加固项。各仓可在此基础上补充仓级细则（如 [system-monitor/SECURITY.md](https://github.com/TuxBuddy/system-monitor/blob/main/SECURITY.md)、manage-service/SECURITY.md）。

## 1. 漏洞报告渠道

- **请勿以公开 issue 报告安全漏洞。**
- 首选渠道：对应仓库 GitHub 的 **私密漏洞报告（Private Vulnerability Reporting / Security Advisories）**；组织级横切问题（跨仓协议、身份、审批链）报告到 [TuxBuddy/TuxBuddy](https://github.com/TuxBuddy/TuxBuddy) 仓库。
- 报告内容请包含：影响面（仓/组件/版本）、复现步骤或 PoC、影响评估（保密性/完整性/可用性）、建议的缓解措施。
- 报告受理后，报告人与维护者在 Security Advisory 私域内协同；披露时间由双方商定（协调披露）。

## 2. 响应目标

| 阶段 | 目标（非对外承诺） |
| --- | --- |
| 确认收到 | ≤ 72 小时 |
| 初步评估与定级 | ≤ 7 天 |
| Critical/High 修复发布 | ≤ 30 天；无法按期时提供缓解措施与时间表 |
| Medium/Low 修复发布 | 随下个常规版本 |

发布修复时同步：受影响版本区间、补丁版本、致谢（经报告人同意）、Advisory 公开。

## 3. 信任模型与安全边界

组织级安全边界即 [ARCHITECTURE.md](./ARCHITECTURE.md) §4 的不变量，安全视角重述：

1. **AI 平面是最高风险面。** ai-service / ai-agent 的任何工具调用不得直接触达生产节点；节点动作只能经控制面下发。AI 产出的动作必须过能力声明（risk_level / approval_required）与审批链（详见 [specs/capability-contract.md](./specs/capability-contract.md)）。
2. **节点侧必须保留拒绝权。** 节点本地策略优先于控制面策略，控制面被攻破或配置错误时节点可拒绝执行（manage-agent#29）。
3. **身份与接入。** 节点注册收敛到一次性注册令牌 + per-agent 令牌 + 可选 mTLS（CN=agent_id 绑定）；共享注册令牌的长期凭据风险按 manage-service#2 收紧（release 模式默认仅一次性令牌）。
4. **默认最小权限。** 远程命令执行默认关闭（`execute_commands: false`）；MCP 默认只读；特权执行与普通采集进程隔离（manage-agent#5）；沙箱不可用时必须 fail closed（ai-agent#2）。
5. **执行与升级完整性。** 升级包签名校验 + 失败自动回滚（manage-agent#4）；软件仓库元数据与包索引 GPG 签名（manage-service 已实现）；诊断任务只允许白名单模板，禁止下发任意 BPF 字节码或 shell（manage-service#9）。
6. **前端会话。** 控制台令牌从 localStorage 迁移到 HttpOnly Cookie / BFF 会话（manage-frontend#3），收敛 XSS 窃取面。
7. **审计完整性。** 所有节点动作（含被本地策略拒绝的）与 AI 工具调用（含被拒绝的）必须落审计：操作者、目标、能力、参数、结果（system-monitor MCP 审计 jsonl、manage-service 审计域）。

## 4. 已知风险与加固项（跟踪 issue）

| 风险 | 跟踪 | 优先级 |
| --- | --- | --- |
| 共享注册令牌边界过宽（长期凭据、不可吊销） | [manage-service#2](https://github.com/TuxBuddy/manage-service/issues/2) | P0 |
| 节点无本地策略、纯执行体 | [manage-agent#29](https://github.com/TuxBuddy/manage-agent/issues/29) | P0 |
| 特权执行器与采集进程未隔离 | [manage-agent#5](https://github.com/TuxBuddy/manage-agent/issues/5) | P0 |
| 升级包缺签名校验与回滚 | [manage-agent#4](https://github.com/TuxBuddy/manage-agent/issues/4) | P0 |
| 前端令牌存 localStorage | [manage-frontend#3](https://github.com/TuxBuddy/manage-frontend/issues/3) | P1 |
| 沙箱不可用时 fail-open | [ai-agent#2](https://github.com/TuxBuddy/ai-agent/issues/2) | P0 |
| ai-service confirm_store Redis 写失败被静默丢弃 | [ai-service#2](https://github.com/TuxBuddy/ai-service/issues/2) | P0 |

## 5. 发布完整性

- 发布产物附 sha256 校验和（system-monitor 已实现）。
- 私有仓库元数据 GPG 签名（manage-service：repomd.xml.asc / InRelease，Go 原生 OpenPGP）。
- 离线安装包 SBOM、制品签名、Helm OCI Chart 标准化：[deploy#3](https://github.com/tuxbuddy/deploy/issues/3)。
- Rust 侧 CI 门禁：`cargo-audit`（RUSTSEC）与 `cargo-deny`（许可证/重复依赖）。
- 各仓按需开启 GitHub Dependabot / code scanning；组织级逐步对齐。
