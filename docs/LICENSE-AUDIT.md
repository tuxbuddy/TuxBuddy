# 跨仓库许可证与著作权审计（LICENSE-AUDIT）

> 审计日期：2026-12-13 · 方法：GitHub API（`repos/tuxbuddy/<repo>` 的 `license` 字段 + 根目录 contents 列表）逐仓核对，并与各仓 README 声明、LICENSE/NOTICE 文件全文对照
> 决策记录：[ADRs/ADR-0001-uniform-license.md](./ADRs/ADR-0001-uniform-license.md) · 来源 issue：tuxbuddy/TuxBuddy#2

> 本文保留 2026-12-13 的审计范围。扁鹊（`bianque`）项目已删除，历史条目仅用于追溯。当前仓库以[组织仓库地图](./GOVERNANCE.md)为准。

> 2026-12-21 增补　原 `manage` 仓已改名为 `deploy`。`ai` 已私有只读归档，独立交付移入 `deploy/ai`。[Ark](https://github.com/tuxbuddy/ark) 已公开，默认分支 `b868863` 未包含 LICENSE 文件。本次可见性调整未选定许可证。
> 2026-12-24 增补　新增公开仓 `manage-plugins`（自 `manage-agent/plugins` 拆出，代码同源）。同日完成 manage 套件溯源确认（见 ADR-0001 决策 2 与本文 §8）：旧系统为 `gitee.com/OpenCloudOS/ocmanager`（根 GPL-2.0）与其被管节点代理 `gitee.com/OpenCloudOS/ocm-agent`（GPL-2.0）；manage 套件（deploy / manage-service / manage-agent / manage-frontend / manage-plugins）统一采用 **GPL-2.0-only**，五仓 LICENSE/NOTICE 与上游残留清理已落地（明细见 §8）。

## 1. 审计结论速览

- 11 个仓库中 **5 个公开仓无 LICENSE 文件**：`ai`、`manage`、`manage-service`、`manage-agent`、`ai-service`。（issue #2 标题计 4 个，实际核对发现 `ai` 仓同样缺失，issue 表格未列出。）
- `ai-service` 处于矛盾状态：Public 可见，但 README 声明"内部专有软件，未经授权不得分发"。
- `manage-frontend` 声明与文件不一致：根目录 LICENSE 是第三方 TDesign 的 MIT（1072 B），README 却称第一方代码继承 `../../LICENSE` 的 GPL v2.0——该路径在独立仓内不存在。
- `ai-agent` 为 GPL-2.0 + NOTICE，源自 ocai-agent，上游义务需持续满足。
- **建议的统一许可证：Apache-2.0**（组织既有多数：TuxBuddy、tuxbuddy.github.io、bianque 均为 Apache-2.0；标准全文见 [assets/LICENSE-Apache-2.0.txt](./assets/LICENSE-Apache-2.0.txt)）。例外与前置条件见 §5 与 ADR-0001。

## 2. 逐仓状态表（2026-12-13 核对）

| 仓库 | 可见性 | 根目录文件 | GitHub API 检测 | README 声明 | 判定 |
| --- | --- | --- | --- | --- | --- |
| TuxBuddy | Public | LICENSE（11358 B） | Apache-2.0 | Apache-2.0（README §License） | ✅ 一致 |
| tuxbuddy.github.io | Public | LICENSE（11358 B） | Apache-2.0 | Apache-2.0（页脚声明） | ✅ 一致 |
| bianque | Private | LICENSE（11358 B） | Apache-2.0 | —（另有 CONTRIBUTING/CODE_OF_CONDUCT/SECURITY） | ✅ 一致 |
| system-monitor | Public | LICENSE（1065 B） | MIT | MIT（README"许可证与安全"节） | ✅ 一致（MIT，`Copyright (c) 2026 tuxbuddy`） |
| ai-agent | Public | LICENSE（17984 B）+ NOTICE（672 B） | GPL-2.0 | GPL-2.0（NOTICE 注明源自 ocai-agent） | ⚠️ 一致，但上游义务需持续核对 |
| manage-frontend | Public | LICENSE（1072 B，**实为 TDesign 的 MIT**） | MIT（API 按根文件识别，非第一方） | 第一方代码"继承 `../../LICENSE` 的 GNU GPL v2.0" | ❌ 声明指向仓外路径，第一方许可缺位 |
| manage-service | Public | 无 | none | 无许可证章节 | ❌ 缺 LICENSE |
| manage-agent | Public | 无 | none | 无许可证章节 | ❌ 缺 LICENSE |
| manage | Public | 无 | none | 无许可证章节 | ❌ 缺 LICENSE |
| ai | Public | 无 | none | 无许可证章节 | ❌ 缺 LICENSE |
| ai-service | Public | 无 | none | "内部专有软件，未经授权不得分发"（README License 节） | ❌ 专有声明 vs Public 可见性矛盾 |

## 3. 问题分析

1. **公开 ≠ 开源**：无许可证的公开仓默认"保留所有权利"，外部用户无法合法复制/修改/贡献，组织自身跨仓组合分发（发行清单、离线安装包、镜像）的权利基础也不清。
2. **ai-service 的矛盾**：Public 可见 + 禁止分发声明，读者实际上处于"能看不能用"状态；要么补齐与现状一致的许可，要么把可见性与声明对齐。
3. **manage 套件的溯源信号**：manage-frontend README 明确写第一方代码"继承 GNU GPL v2.0"——manage 套件（tuxmanger 三件套重构而来）可能携带旧系统的 GPL-2.0 渊源。**这决定了该套件不能盲目套 Apache-2.0**，必须先做权利/溯源确认（ADR-0001 决策 2）。
4. **上游义务**：ai-agent（ocai-agent，GPL-2.0 + NOTICE）已留 NOTICE；manage-service / manage-agent / ai-service 与 OpenCloudOS 上游（ocai-service / ocai-agent 等）的渊源需逐项核对传染性与 attribution 义务。

## 4. 统一许可证建议

- **组织默认：Apache-2.0**。理由：与既有多数仓一致；含显式专利授权，利于企业采用与生态协作；README/官网页脚已对外声明 Apache-2.0。可直接套用的全文：[assets/LICENSE-Apache-2.0.txt](./assets/LICENSE-Apache-2.0.txt)（与组织既有 LICENSE 同一份标准文本）。建议的版权行格式（Apache-2.0 附录样式）：`Copyright 2026 The TuxBuddy Authors`。
- **例外（保持/另定）**：
  - `ai-agent`：**保持 GPL-2.0-only + 现有 NOTICE**（上游义务，不迁移）；
  - manage 套件（manage / manage-service / manage-agent）与 manage-frontend 第一方代码：溯源确认无 GPL-2.0 渊源 → Apache-2.0；确认继承旧系统 GPL-2.0 → 该套件统一 GPL-2.0 并补全 LICENSE/NOTICE；
  - `system-monitor`：保持 MIT（已一致，无需迁移；如组织希望全库归一可另行评审，非必须）。

## 5. 逐仓整改动作

| # | 仓库 | 动作 | 前置条件 |
| --- | --- | --- | --- |
| 1 | ai / manage / manage-service / manage-agent | 根目录补 LICENSE（按 §4 溯源结论选 Apache-2.0 或 GPL-2.0 全文）；README 加 License 节并指向仓内文件 | 逐仓溯源审计：来源项目与版权人、贡献记录、上游义务（含 GPL 传染性）、第三方依赖再分发授权 |
| 2 | ai-service | 二选一：(a) 补 Apache-2.0 LICENSE、删除"内部专有"声明、README 同步；(b) 保持专有 → 转 Private 或 README 给出明确受限使用说明 | 同上 + 权利人决策（记录到 ADR-0001 后续动作） |
| 3 | manage-frontend | ① 第一方许可定案后，根目录 LICENSE 换为第一方全文；② TDesign MIT 移至 `THIRD-PARTY-NOTICES.md`（或 licenses/ 目录）保留；③ README License 节改为区分"第一方许可"与"TDesign（第三方，MIT）"且只引用仓内路径 | 溯源审计（README 现有 GPL v2.0 声明需权利人确认） |
| 4 | ai-agent | 不改许可证；核对 NOTICE 与 ocai-agent 上游义务清单留档（go 依赖许可声明已覆盖） | 上游仓库权利声明核对 |
| 5 | TuxBuddy | 本审计留档 + ADR-0001；提供可直接套用的 Apache-2.0 文本（assets/LICENSE-Apache-2.0.txt） | — |
| 6 | 全部公开仓 | README 的 License 节与根目录文件一致性检查纳入评审核对；LICENSE 引用链接检查进 CI（tuxbuddy/TuxBuddy#2 验收项） | 各仓 CI 就绪 |

## 6. 溯源审计清单（对缺 LICENSE 仓执行）

对每个待整改仓，逐项确认并留档到本文件附录：

- [x] 来源项目与上游仓库（ocai-service / ocai-agent / tuxmanger / footstone / sysdiagnose 等）及其许可证；
- [x] 版权主体与贡献记录（CLAs/DCO 情况）；
- [x] 现有许可证义务：GPL-2.0 传染范围、NOTICE/attribution 要求、修改声明义务；
- [x] 第三方依赖的再分发授权（go.mod/go.sum、Cargo.lock、npm 依赖的许可证清单）；
- [x] 二进制分发物（镜像、安装包）的许可声明与源码提供义务（若 GPL）；
- [x] 结论：该仓采用 Apache-2.0 / GPL-2.0 / 其他，写入 §5 表格状态。

> 2026-12-24 回填：manage 套件（5 仓）溯源审计与整改闭环完成，证据见 §8.1（来源与结论）、§8.2（逐仓状态）、§8.3（上游 GPL-3.0-or-later 文件头冲突处理）、§8.4（§5 闭环状态）；`ai-service` 仍待权利人定案，不在本次勾销范围。

## 7. 追踪

- 本审计由 tuxbuddy/TuxBuddy#2 发起；整改动作落地后在本文件勾销，并在各仓 PR 中回链本文件与 ADR-0001。
- 后续每次组织级评审（GOVERNANCE.md §6）复核一次全仓许可一致性。
- 2026-12-24：manage 套件（5 仓）完成溯源结论、GPL-2.0-only 许可落地与 GPL-3.0-or-later 残留清理，闭环记录见 §8；#6 README License 一致性 CI 门禁已在五仓接入（见 §8.4）；`ai-service` 仍待定案。

## 8. 2026-12-24 修订：manage 套件溯源结论与整改闭环

### 8.1 溯源结论

- **旧系统**：`gitee.com/OpenCloudOS/ocmanager`（根 LICENSE / README / NOTICE 均为 GPL-2.0）与 `gitee.com/OpenCloudOS/ocm-agent`（Gitee 元数据 GPL-2.0，根 LICENSE 为 GPLv2 全文）。
- **manage-agent**：初始提交 `d06cd88` 即 `ocm-agent` 迁移版（初版 README「迁移说明（从 ocm-agent 到 manage-agent）」），初版 `go.mod` 直接依赖 `gitee.com/OpenCloudOS/ocmanager/tms/{pkg,proto}`。
- **manage-frontend**：初始提交 `45d5181` 整体迁入 `manager/frontend`，初版 README 明示「第一方代码继承仓库根 GNU GPL v2.0（见 `../../LICENSE`）」；`cb86ea1` 删除该声明语句不消灭既有 GPL 义务。
- **manage-service**：初始版本 `4e118a2` 为「旧系统重构后的控制面服务」，早期依赖 `ocmanager/tms/pkg`；`ec73557` 将帧协议移植为 `internal/protocol`，`78a146a` 下线 legacy 兼容面。
- **manage-plugins**：由 `manage-agent/plugins` 经 `git subtree split` 拆出（保留同一历史），随套件采用 GPL-2.0-only。
- **结论**：GPL 系派生且与 Apache-2.0 不兼容 → manage 套件统一 **GPL-2.0-only**（SPDX: `GPL-2.0-only`），与 `ai-agent` 同许可域。

### 8.2 逐仓整改状态（2026-12-24）

| 仓库 | 状态 | 落点 |
| --- | --- | --- |
| manage-agent | ✅ | 根 `LICENSE`（GPL-2.0 全文）+ `NOTICE` + README 许可证节；`PLUGINS_VERSION` 与 `protocol` 依赖升至 v0.2.0；GitHub 识别 GPL-2.0 |
| manage-plugins | ✅ | 根 `LICENSE` + `NOTICE` + README 许可证节；移除未使用的 tms 来源旧协议包（仅保留 `protocol/agent`）并重生成 pb → 整仓 `v0.2.0` / `protocol/v0.2.0`；GitHub 识别 GPL-2.0 |
| manage-service | ✅ | 根 `LICENSE` + `NOTICE` + README 许可证节；删除无引用的 `internal/protocol/`（原移植自 `tms/pkg/protocol` 的死代码） |
| manage-frontend | ✅ | 根 `LICENSE` 换第一方 GPL-2.0 全文；原 TDesign MIT 迁移至 `THIRD-PARTY-NOTICES.md`；新增 `NOTICE`；README/README-zh_CN 许可节区分第一方 GPL-2.0-only 与第三方 TDesign MIT；`package.json` 增加 `"license": "GPL-2.0-only"` |
| deploy | ✅ | 根 `LICENSE` + `NOTICE` + README 许可证节；`release.yaml` 登记 manage-plugins v0.2.0 |
| ai-service | ⏳ | 「专有声明 vs Public 可见性」二选一仍未定案（不在本轮范围） |

### 8.3 上游 GPL-3.0-or-later 文件头冲突与处理

- **冲突事实**：ocmanager 根 LICENSE/README/NOTICE 声明 GPL-2.0，但 `tms/**`（`tms/pkg/protocol`、`tms/proto/*.proto` 等）与 `ocm-agent` 部分源码头写的是 `GPL-3.0-or-later`。
- **已清理的套件内残留**：
  - `manage-service/internal/protocol/{codec.go,protocol.go}`：自 `tms/pkg/protocol` 移植，legacy 下线后已无引用 → **已删除**。
  - `manage-plugins/protocol/{asset,command,common,data,file,heartbeat,task}` 及其 `proto/` 源：来自 `tms/proto/*` 且全仓无引用 → **已移除**；`protocol/agent/*` 来自 `manager/backend/protocol/agent`（无 GPL-3.0-or-later 头，属根 GPL-2.0 管辖），保留并用 protoc 重新生成（raw descriptor 的 `go_package` 更新为 manage-plugins）。
- **仍记录待澄清**：`ocm-agent` 部分源码头（如 `cmd/ocm-agent/main.go`）同样标 GPL-3.0-or-later，与上游根 LICENSE 的 GPL-2.0 不一致；按上游根许可声明采用 GPL-2.0-only 落定，建议后续与 OpenCloudOS 上游澄清文件头是否模板误写。

### 8.4 §5 整改表闭环状态

- #1（ai / manage / manage-service / manage-agent）：manage 套件三仓已补 LICENSE/NOTICE/README（2026-12-24）；`ai` 已归档不再处理。
- #3（manage-frontend）：已闭环（TDesign MIT → `THIRD-PARTY-NOTICES.md`，第一方 GPL-2.0 全文已补）。
- #2（ai-service）：仍开，待权利人二选一。
- #6（README License 一致性检查进 CI）：**已闭环（2026-12-24）**——manage 套件五仓（manage-agent、manage-plugins、manage-service、manage-frontend、deploy）CI 均新增 `license-check` job，运行逐仓自带的 `scripts/ci/check-license.sh`：校验根 `LICENSE`（GPL-2.0 全文）与 `NOTICE`（SPDX GPL-2.0-only 声明）、README（及存在时的 README-zh_CN）「许可证/许可/License」章节声明 GPL-2.0-only 且以相对链接指向 `./LICENSE` / `./NOTICE`（链接目标须存在、不得残留 Apache 声明）、存在 `THIRD-PARTY-NOTICES.md` 时校验 TDesign MIT 声明与引用、根 `package.json` 的 `license` 字段。

## 9. 2026-12-27　新增公开组合包的三仓分发登记

范围是 [A03](https://github.com/tuxbuddy/TuxBuddy/issues/36) 的新增组合包与镜像再分发。已发布的标签和各产品仓独立发布记录保留。下表仅登记当前可核对的材料、确认责任和本次打包选择。没有签发、替换或推断任何许可证。

| 仓库与核对版本 | 来源与待核实内容 | 授权依据和确认责任 | 本次新增公开组合包 |
|---|---|---|---|
| [ai-service v0.3.0](https://github.com/tuxbuddy/ai-service/tree/v0.3.0) | 核对服务程序、diagagent、diaglite、镜像、配置与第三方依赖。沿用 §8.4 的待决记录 | [README 的 License 声明](https://github.com/tuxbuddy/ai-service/blob/v0.3.0/README.md#license) 限制未经授权的分发。AI 维护者负责向权利人取得对应版本、制品和渠道的书面决定。未登记授权人及授权文件 | 不纳入上述制品。仅保留上游说明链接，独立部署由对应维护者确认 |
| [ark 0.3.0 源码快照](https://github.com/tuxbuddy/ark/tree/b46690fe7ed868d5b0d84c9f6569da1df84d9f42) | 核对 [内嵌管理页](https://github.com/tuxbuddy/ark/blob/b46690fe7ed868d5b0d84c9f6569da1df84d9f42/internal/web/api.go)、静态依赖、[生成的接口文档](https://github.com/tuxbuddy/ark/blob/b46690fe7ed868d5b0d84c9f6569da1df84d9f42/docs/embed.go)、服务二进制和镜像 | 快照根目录未见 LICENSE。资产维护者负责逐项核实第一方授权人和第三方声明。未登记可覆盖这些制品的授权 | 不捆绑程序、静态副本或镜像。保留按需外部接入说明 |
| [kubuddy-service v0.6.0](https://github.com/tuxbuddy/kubuddy-service/tree/7d433dcaae4d9e38ef5b6fb74024f7cfa4870b96) | 对照 [旧版来源说明](https://github.com/tuxbuddy/kubuddy-service/blob/d2a8f178331be0d94b3f63ad3aacb6561c71c1b4/README.md)、[IDL](https://github.com/tuxbuddy/kubuddy-service/tree/7d433dcaae4d9e38ef5b6fb74024f7cfa4870b96/idl)、[生成代码](https://github.com/tuxbuddy/kubuddy-service/tree/7d433dcaae4d9e38ef5b6fb74024f7cfa4870b96/kitex_gen)、[数据库定义](https://github.com/tuxbuddy/kubuddy-service/tree/7d433dcaae4d9e38ef5b6fb74024f7cfa4870b96/pkg/ddl)、同版控制台和镜像逐项核对 | 标签根目录未见 LICENSE。KuBuddy 维护者负责向权利人确认来源及生成物的分发范围，记录复核人和许可文件。未登记针对服务端的分发授权 | 不捆绑接口生成物、服务端、数据库副本或合并镜像。控制台和 SDK 的单独许可不代替此项决定 |

**更名复核**　服务端已恢复 kubuddy-service 仓名。[v0.6.1 对应提交](https://github.com/tuxbuddy/kubuddy-service/tree/bff2fa10f3f9571ea06f5075d4b9657e3b13113e) 根目录仍未见 LICENSE、COPYING 或 NOTICE。分发依据仍待确认，沿用上表限制。[离线包检查](https://github.com/tuxbuddy/deploy/pull/62) 同时覆盖新旧上游名。

**复核办法**　核对相应提交的根文件、README、实际交付物和内嵌来源。各仓维护者补齐授权主体、可公开引用的依据、适用版本与摘要、可分发渠道、必要声明、有效期与撤回条件。涉及非公开文件时仅登记受控索引。由组织维护者复核并在 A03 留痕，交付维护者再通过 PR 修改组合包清单和测试。版本、来源、授权或渠道变化后重新核对。

**交付检查**　组合发行的实际制品清单、离线包内镜像和安装默认服务必须一致。未决组件不得借由旧输出目录、镜像自动拉取或默认安装重新进入。现有产品独立运行方式与本条的打包范围分开，见 [deploy #57](https://github.com/tuxbuddy/deploy/issues/57)。

## 10. 2027-01-02　kubuddy-service 补充 MIT 许可证

- [kubuddy-service v0.10.0](https://github.com/tuxbuddy/kubuddy-service/releases/tag/v0.10.0) 在根目录补充 MIT `LICENSE`（版权行 `Copyright (c) 2026 yi-nology (KuBuddy)`，与 kubuddy-sdk、kubuddy 同文本），README 增加 License 节并以相对链接指向仓内文件（tuxbuddy/kubuddy-service#176）。
- §9 中 v0.6.0 标签未见 LICENSE 的记录仅适用于该历史版本。本条仅登记许可文件的补齐，不代替维护者对权利来源和第三方依赖分发范围的确认。
