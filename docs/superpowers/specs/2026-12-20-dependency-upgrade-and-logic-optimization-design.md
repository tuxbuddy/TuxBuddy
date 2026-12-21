# TuxBuddy 依赖升级与逻辑优化设计

> **适用范围更新（2026-12-21）**　本文保留原依赖评估与当时的工作区快照。扁鹊项目已删除，涉及它的步骤已取消。Ark 由 [tuxbuddy/ark](https://github.com/tuxbuddy/ark) 独立维护，按[当前实施基线](../../specs/2026-12-19-cmdb-ark-design.md)执行。

- 日期：2026-12-20
- 状态：已确认（用户选择「全量含大版本迁移」，并确认分批设计与 ark 只验证不代提交）
- 范围：TuxBuddy 工作区的一手依赖清单、构建链、UI 框架、CI Actions 与 Docker 基础镜像

## 1. 背景与现状证据

只读扫描（`go list -m -u all`、`npm outdated`、`cargo update --dry-run`）显示：

- Go 各仓存在 oekit/oagentkit、OTel、x/crypto、cloud SDK 等更新；其中包含大量间接依赖，不能全量 `go get -u`。
- `manage-frontend` 有 28 项 npm 更新，包含 Vite 8、TypeScript 7、ESLint 10、Vitest 5、TDesign、CodeMirror 6 等迁移型升级。
- `bianque/web` 有 23 项 npm 更新，包含 React 19、antd 6、Vite 8、TypeScript 7、ESLint 10 等迁移型升级。
- `system-monitor` 有 27 个兼容锁文件更新。
- `manage-service`、`manage-frontend`、`bianque` 存在其他会话的未提交改动；`ark` 尚无首个提交。
- `deploy/website` 也有独立 `package.json` 与 `package-lock.json`，纳入统一盘点。

## 2. 目标与非目标

目标：

1. 所有一手依赖清单都得到显式处理：可安全升级的升级，迁移型升级完成代码适配，不适合升级的记录原因。
2. 依赖升级后构建、lint、类型检查、单测、关键冒烟与跨仓一致性门禁通过。
3. 只对有证据的问题做逻辑优化，并用测试或前后对比证明。

非目标：

- 不做无边界架构重构、产品行为变更或 UI 重设计。
- 不覆盖其他会话未提交工作，不提交 `ark` 的未跟踪源码。
- 不盲目升级所有间接依赖，不跟随 npm 的异常「降级」结果（如 `commitizen`、`crypto-js`）。
- 本轮不自动部署生产环境。

## 3. 基线与隔离

- 先 `git fetch`，在各仓建立独立干净工作树和分支；当前脏工作区只读，不作为升级基线。
- 每个仓先运行基线测试并记录既有失败；只有升级新引入的失败计入本轮整改。
- `manage-service` 的 oekit 升级必须与 `scripts/oekit-version-matrix.txt` 同 PR 更新。
- 跨仓契约或 `release.yaml` 受影响时，同步运行 `scripts/check-release-consistency.py`。

## 4. 分批实施

### 批次 A：Go 与 Rust

- 仓：`manage-service`、`manage-agent`、`ai-service`、`ai-agent`、`system-monitor`。
- 只直接升级一手依赖；锁文件/间接依赖随 `go mod tidy`、`cargo update` 解析。
- 处理 oekit/oagentkit、OTel、x/crypto、cloud SDK 等 API 或行为差异。
- Rust 先落地 27 个兼容锁文件更新，再处理编译器/Clippy 暴露的问题。

### 批次 B：前端构建链

- 仓：`manage-frontend`、`bianque/web`、`deploy/website`。
- 迁移 Vite 8、TypeScript 7、ESLint 10、Vitest 5、jsdom 与相关插件。
- 先恢复 lint、typecheck、单测和生产构建，再进入 UI 框架迁移。
- pnpm/npm 锁文件必须与包管理器版本和 CI 一致。

### 批次 C：UI、编辑器与运行时迁移

- `manage-frontend`：TDesign、chat、icons、markdown-it、protobufjs；CodeMirror 5 → 6 单独提交。
- `bianque/web`：React 19、antd 6、icons、markdown、zustand、Vite/TS/ESLint 配套迁移。
- `bianque` Go 仓与 `deploy/website` 同步完成依赖升级和测试。
- CI Actions 与 Docker 基础镜像只升级有明确兼容证据的版本；大版本另列迁移说明。

### ark 的约束

- 在独立副本完成依赖升级与测试，输出可应用补丁和验证结果。
- 若实施时仍无首个基线提交，不代其他会话提交未跟踪源码，不纳入本轮 PR。

## 5. 逻辑优化准入

仅允许以下三类：

1. 依赖升级必需的 API、配置或行为适配；
2. 基线测试、静态检查、竞态检查或迁移验证暴露的真实缺陷；
3. 迁移中确认的重复封装，且有既有测试保护（如编辑器封装、认证会话、oekit 原语替换）。

每项优化须在提交说明中给出证据，不得以「顺手优化」扩大范围。

## 6. 验证与交付

- Go：`go test ./...`、`go vet ./...`、变更包 `-race`、`check-oekit-drift.sh`、构建验证。
- 前端：`lint`、`typecheck`、单测、生产构建；关键页面（登录、告警、终端、编辑器）冒烟。
- Rust：`cargo test --workspace`、`cargo clippy --workspace --all-targets`。
- 跨仓：`check-release-consistency.py`、`deploy/scripts/ci/selftest.sh`。
- 每仓独立分支、显式路径 `git add`、独立提交并推送、独立 PR；批次间不合并，便于单独回滚。
- 发现基线已有失败时如实记录，不冒充本轮全部修复；未完成的验证项在交付中明确列出。

## 7. 验收标准

- 所有一手依赖清单均有处理结果，无遗漏的 package.json/go.mod/Cargo.toml/CI/Docker 基线。
- 迁移型升级不依赖 `--force` 或跳过 peer 检查来伪造成功。
- 所有本轮改动仓的约定测试与构建通过；既有失败与未验证项单独列出。
- 逻辑优化均有测试或前后对比证据，无未授权的行为变更。
