# ADR-0001：组织默认许可证采用 Apache-2.0（例外逐仓确认）

- 状态：Proposed（对受影响仓库生效前，须先完成权利/溯源确认，见 tuxbuddy/TuxBuddy#2）
- 日期：2026-12-13
- 决策层级：L3（组织级）
- 关联：[LICENSE-AUDIT.md](../LICENSE-AUDIT.md)、tuxbuddy/TuxBuddy#2

> 本文保留 2026-12-13 的审计范围。扁鹊（`bianque`）项目已删除，历史条目仅用于追溯。当前仓库以[组织仓库地图](../GOVERNANCE.md)为准。

## 背景

组织 11 个仓库的许可证现状经审计（2026-12-13，GitHub API + 文件核对）为四种状态：

- Apache-2.0：TuxBuddy、tuxbuddy.github.io、bianque（私有）；
- MIT：system-monitor（Copyright (c) 2026 tuxbuddy）；manage-frontend 根目录 LICENSE 实为第三方 TDesign 的 MIT；
- GPL-2.0 + NOTICE：ai-agent（源自 ocai-agent）；
- 无 LICENSE：ai、manage、manage-service、manage-agent、ai-service（共 5 个公开仓）；其中 ai-service README 声明"内部专有软件，未经授权不得分发"，与 Public 可见性矛盾。

无 LICENSE 的公开仓默认保留全部权利，外部用户无法合法使用/贡献，跨仓组合分发的权利基础不清；组织需要统一的默认许可证以支撑生态协作与组合分发。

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
   - manage 套件（manage / manage-service / manage-agent）与 manage-frontend 第一方代码：**先完成溯源审计**——manage-frontend README 声明第一方代码继承 GPL v2.0，若确认 manage 套件源自旧系统（tuxmanger）的 GPL-2.0 代码，则该套件采用 GPL-2.0 而非 Apache-2.0；确认无 GPL 渊源方可采用 Apache-2.0；
   - `ai-service`：解决"专有声明 vs Public 可见性"矛盾（补 Apache-2.0 并删除专有声明，或转 Private），二选一后定案。
3. 在上述权利确认完成之前，**不**对各仓批量改许可证（评审结论：先审计再改许可）。
4. manage-frontend 根 LICENSE（TDesign MIT）转为第三方声明（如 THIRD-PARTY-NOTICES），仓库内补第一方许可证全文，README 引用改指向仓内真实路径。

## 后果

- 正面：外部用户获得明确的使用/贡献授权；组合分发（发行清单 release.yaml、离线安装包）有了权利基础；ai-service 矛盾状态被强制收敛。
- 负面 / 义务：Apache-2.0 要求保留 NOTICE 与版权声明、标注修改；若 manage 套件最终定为 GPL-2.0，则组织内将长期存在 Apache-2.0 与 GPL-2.0 两个许可域，二者代码互拷需谨慎。
- 后续动作：
  - [ ] 逐仓溯源审计（版权人、贡献记录、上游义务、第三方依赖再分发授权）→ [LICENSE-AUDIT.md](../LICENSE-AUDIT.md)
  - [ ] 审计通过后按 [docs/assets/LICENSE-Apache-2.0.txt](../assets/LICENSE-Apache-2.0.txt) 补 LICENSE 文件并同步 README
  - [ ] ai-service 二选一定案并留档
  - [ ] 各仓 README 的 License 声明与仓内文件一致性检查进 CI/评审核对
