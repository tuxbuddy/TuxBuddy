# ADR-0001：组织默认许可证采用 Apache-2.0（例外逐仓确认）

- 状态：Accepted（2026-12-24 修订：manage 套件溯源结论落定并完成许可落地与上游残留清理，统一 GPL-2.0-only；ai-service 例外尚待定案）
- 日期：2026-12-13（2026-12-24 修订）
- 决策层级：L3（组织级）
- 关联：[LICENSE-AUDIT.md](../LICENSE-AUDIT.md)、tuxbuddy/TuxBuddy#2

> 2026-12-24 修订：manage 套件溯源确认完成，决策 2 的 manage 套件分支已落定并完成落地（五仓均已补 LICENSE / NOTICE / README 许可证节，并完成上游 GPL-3.0-or-later 残留清理；明细回填 [LICENSE-AUDIT.md](../LICENSE-AUDIT.md) §8）。2026-12-13 的背景与备选方案保留原文。扁鹊（`bianque`）项目已删除，历史条目仅用于追溯。当前仓库以[组织仓库地图](../GOVERNANCE.md)为准。

## 背景

组织 11 个仓库的许可证现状经审计（2026-12-13，GitHub API + 文件核对）为四种状态：

- Apache-2.0：TuxBuddy、tuxbuddy.github.io、bianque（私有）；
- MIT：system-monitor（Copyright (c) 2026 tuxbuddy）；manage-frontend 根目录 LICENSE 实为第三方 TDesign 的 MIT；
- GPL-2.0 + NOTICE：ai-agent（源自 ocai-agent）；
- 无 LICENSE：ai、manage、manage-service、manage-agent、ai-service（共 5 个公开仓）；其中 ai-service README 声明"内部专有软件，未经授权不得分发"，与 Public 可见性矛盾。

无 LICENSE 的公开仓默认保留全部权利，外部用户无法合法使用/贡献，跨仓组合分发的权利基础不清；组织需要统一的默认许可证以支撑生态协作与组合分发。

2026-12-24 修订补充：manage 套件完成溯源确认，确认为旧系统 GPL-2.0 代码的衍生/重构，按决策 2 采用 GPL-2.0-only；组织仓库增至 11 个活跃仓（新增自 manage-agent 拆出的 manage-plugins，随 manage 套件同许可）。

## 备选方案

| 方案 | 优点 | 代价 |
| --- | --- | --- |
| A. 默认 Apache-2.0，例外逐仓确认 | 与组织多数仓一致（TuxBuddy / bianque / 官网）；带显式专利授权，利于生态采用；GPL 系项目可向上组合 | 需逐仓完成溯源审计；Apache-2.0 与 GPL-2.0-only 单向不兼容，GPL 仓不能反向并入 |
| B. 默认 GPL-2.0 | 与旧系统渊源（manage-frontend README 声明第一方代码继承 GPL v2.0）一致 | 收紧商业采用；与已声明 Apache-2.0 的三个仓冲突，返工更大 |
| C. 维持现状（各仓各自为政） | 无迁移成本 | 缺 LICENSE 的仓持续不可用；ai-service 矛盾状态无法解决 |

## 决策

1. 组织**默认许可证为 Apache-2.0**（SPDX: Apache-2.0），适用于新仓库及溯源确认干净的第一方代码。
2. **例外**（不适用默认值，逐仓确认后定案）：
   - `ai-agent`：保持 GPL-2.0-only + NOTICE（源自 ocai-agent 的上游义务）；
   - **manage 套件（`deploy`、`manage-service`、`manage-agent`、`manage-frontend`、`manage-plugins`）：已确认继承旧系统 GPL-2.0 渊源，统一采用 GPL-2.0-only（SPDX: `GPL-2.0-only`），不适用 Apache-2.0 默认值。**
     溯源结论（2026-12-24，明细回填 [LICENSE-AUDIT.md](../LICENSE-AUDIT.md)）：
     - 旧系统 = `gitee.com/OpenCloudOS/ocmanager`（根 LICENSE / README / NOTICE 均声明 GPL-2.0）与其被管节点代理 `gitee.com/OpenCloudOS/ocm-agent`（GPL-2.0）；
     - `manage-agent` 初始提交 `d06cd88` 即 `ocm-agent` 迁移版（初版 README「迁移说明（从 ocm-agent 到 manage-agent）」），初版 `go.mod` 直接 `require gitee.com/OpenCloudOS/ocmanager/tms/{pkg,proto}`；
     - `manage-frontend` 初始提交 `45d5181` 整体迁入 `manager/frontend`，当时 README 明示第一方代码继承根 GPL-2.0（`cb86ea1` 删除该声明语句不消灭既有 GPL 义务）；
     - `manage-service` 初始版本为旧系统重构（早期依赖 `ocmanager/tms/pkg`，`ec73557` 将帧协议移植为 `internal/protocol`，`78a146a` 下线 legacy 兼容面后该目录已无引用）；
     - `manage-plugins` 由 `manage-agent/plugins` 经 `git subtree split` 拆出（保留同一历史），随套件采用 GPL-2.0-only。
     - **落地进度（2026-12-24 完成）**：五仓均已补根 `LICENSE`（GPL-2.0 全文）+ `NOTICE`（SPDX: GPL-2.0-only）+ README 许可证节。`manage-frontend` 根 `LICENSE` 已换为第一方 GPL-2.0 全文，原 TDesign MIT 移至 `THIRD-PARTY-NOTICES.md`，`package.json` 增加 `license: GPL-2.0-only`；`manage-agent` 与 `manage-plugins` 的 GitHub 许可证检测为 GPL-2.0。五仓 CI 均已新增 `license-check` job（运行逐仓 `scripts/ci/check-license.sh`），校验 README 许可声明与仓内 `LICENSE` / `NOTICE` 一致。
     - **上游 GPL-3.0-or-later 残留清理（2026-12-24 完成）**：上游 `ocmanager` 的 `tms/**`（以及 `ocm-agent` 部分源码头）文件头写 `GPL-3.0-or-later`，与根 LICENSE/NOTICE 的 GPL-2.0 不一致。套件内对应残留已清理：① `manage-service/internal/protocol/{codec.go,protocol.go}`（原移植自 `tms/pkg/protocol`，legacy 下线后已无引用）已删除；② `manage-plugins/protocol/{asset,command,common,data,file,heartbeat,task}` 及其 `proto/` 源（来自 `tms/proto/*`，全仓无引用）已移除，仅保留来自 `manager/backend/protocol/agent`（根 GPL-2.0）的 `protocol/agent` 并重新生成 pb.go；插件仓升 `v0.2.0` / `protocol/v0.2.0`，`manage-agent` 的 `PLUGINS_VERSION` 与 `protocol` 依赖升至 v0.2.0。上游 `ocm-agent` 文件头不一致仍记录在 [LICENSE-AUDIT.md](../LICENSE-AUDIT.md) §8，建议后续与 OpenCloudOS 澄清（不阻塞当前许可落定）。
   - `ai-service`：解决"专有声明 vs Public 可见性"矛盾（补 Apache-2.0 并删除专有声明，或转 Private），二选一后定案（尚未定案）。
3. 除已确认的 manage 套件外，其余未完成溯源确认的仓库暂不批量改许可证（`ai-service` 等待权利人定案）。
4. `manage-frontend` 根 LICENSE（TDesign MIT）转为第三方声明（如 `THIRD-PARTY-NOTICES`），仓库内补第一方许可证全文，README 引用改指向仓内真实路径。

## 后果

- 正面：外部用户获得明确的使用/贡献授权；组合分发（发行清单 release.yaml、离线安装包）有了权利基础；ai-service 矛盾状态被强制收敛。
- 负面 / 义务：manage 套件定为 GPL-2.0-only 后，组织内将长期存在 Apache-2.0（组织文档/官网）与 GPL-2.0-only（manage 套件、ai-agent）两个许可域，二者代码互拷需谨慎；GPL-2.0 要求保留版权声明与 NOTICE，分发衍生作品须提供完整源码并沿用 GPL-2.0-only。
- 后续动作：
  - [x] manage 套件逐仓溯源审计（2026-12-24 完成，结论见决策 2；明细回填 LICENSE-AUDIT）
  - [x] `manage-agent`、`manage-plugins` 补 LICENSE + NOTICE + README 许可证节（2026-12-24）
  - [x] `manage-service`、`manage-frontend`、`deploy` 补 GPL-2.0-only LICENSE / NOTICE（`manage-frontend` 同时处理 TDesign MIT 第三方声明）（2026-12-24）
  - [x] 清理上游 GPL-3.0-or-later 文件头冲突：删除 `manage-service/internal/protocol` 死代码；移除 `manage-plugins/protocol` 未使用的 tms 来源旧协议包，仅保留 `protocol/agent`（2026-12-24）
  - [ ] `ai-service` 二选一定案并留档
  - [ ] 审计通过后按 [docs/assets/LICENSE-Apache-2.0.txt](../assets/LICENSE-Apache-2.0.txt) 给其余仓库补 Apache-2.0 LICENSE 并同步 README
  - [x] 各仓 README 的 License 声明与仓内文件一致性检查进 CI（manage 套件五仓 CI 已新增 `license-check` job + `scripts/ci/check-license.sh`，2026-12-24）；评审核对仍按 GOVERNANCE §6 定期进行
