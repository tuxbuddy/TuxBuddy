# Go/Rust 依赖升级与逻辑优化 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在独立工作树中完成 manage-service、manage-agent、ai-service、ai-agent 与 system-monitor 的直接依赖升级、必要逻辑适配和完整验证。

**Architecture:** 先记录基线，再按仓升级直接依赖并运行该仓门禁；oekit 钉版矩阵与 go.mod 同 PR 更新，Rust 只先落地兼容锁文件更新。逻辑修改只由测试、vet、race、编译器或 Clippy 的证据驱动。

**Tech Stack:** Go 1.27、oekit/oagentkit、Rust workspace、Cargo、Clippy。

## Global Constraints

- 不读取或覆盖当前脏工作区；所有改动都在独立分支和干净工作树。
- 间接依赖只随直接依赖和锁文件解析升级，不运行无筛选的 `go get -u`。
- `manage-service` 的 oekit 变更必须同步 `scripts/oekit-version-matrix.txt`。
- 不做无证据重构；每仓独立提交、推送和 PR。

---

### Task 1: 基线与工作树

**Files:**
- Create: 各仓 `.worktrees/dependency-upgrade-20261220` 工作树（不进入版本控制）
- Modify: 无

**Interfaces:**
- Produces: 各仓基线测试记录，供后续区分既有失败与新增失败。

- [ ] **Step 1: 拉取远端并为 manage-service、manage-agent、ai-service、ai-agent、system-monitor 建立干净工作树**
- [ ] **Step 2: 分别运行 `go test ./...`、`go vet ./...`，以及 Rust 的 `cargo test --workspace` 和两档 Clippy；记录既有失败**
- [ ] **Step 3: 确认后续提交只使用显式路径 `git add`**

### Task 2: manage-service 直接依赖升级

**Files:**
- Modify: `go.mod`、`go.sum`、`scripts/oekit-version-matrix.txt`
- Modify: 仅由编译/测试证据指出的 `internal/**`、`cmd/**` 文件
- Test: 变更包的 `*_test.go`

**Interfaces:**
- Produces: 与 go.mod 完全一致的 oekit 钉版矩阵和可构建服务。

- [ ] **Step 1: 枚举直接模块并逐模块升级到可兼容的最新版本**

```bash
go list -m -f '{{if not .Indirect}}{{.Path}} {{.Version}}' all
go list -m -u -f '{{if .Update}}{{.Path}} {{.Version}} -> {{.Update.Version}}{{end}}' all
```

- [ ] **Step 2: 用 `go get <module>@<version>` 逐个升级直接模块，随后 `go mod tidy`；oekit 变化同步到矩阵**
- [ ] **Step 3: 运行 `bash scripts/check-oekit-drift.sh`、`go test ./...`、`go vet ./...`、变更包 `go test -race` 和 `make build`**
- [ ] **Step 4: 仅修复本轮新增失败；为逻辑适配补回归测试**
- [ ] **Step 5: 显式提交 go.mod/go.sum、矩阵和必要源码/测试，推送并创建 PR**

### Task 3: manage-agent、ai-service、ai-agent 依赖升级

**Files:**
- Modify: 各仓 `go.mod`、`go.sum`
- Modify: 仅由测试/vet/race 证据指出的源码与测试

**Interfaces:**
- Produces: 三个仓各自可验证的依赖升级 PR。

- [ ] **Step 1: 按 Task 2 的直接模块清单逐仓升级并 `go mod tidy`；不直接复制 manage-service 的间接版本**
- [ ] **Step 2: 每仓运行 `go test ./...`、`go vet ./...`、变更包 `go test -race` 和该仓构建命令**
- [ ] **Step 3: 对 oekit/oagentkit 原语替换只保留有测试覆盖的逻辑优化**
- [ ] **Step 4: 分仓提交、推送并创建 PR**

### Task 4: system-monitor 锁文件与依赖验证

**Files:**
- Modify: `Cargo.lock`
- Modify: 仅由编译器/Clippy 证据指出的 `apps/**`、`crates/**`

**Interfaces:**
- Produces: 兼容锁文件升级和完整 Rust 验证记录。

- [ ] **Step 1: 运行 `cargo update`，核对只包含兼容更新；若直接依赖需大版本迁移则单独提交**
- [ ] **Step 2: 运行 `cargo build --release`、`cargo test --workspace`、`cargo test --workspace --no-default-features`**
- [ ] **Step 3: 运行两档 `cargo clippy ... -- -D warnings`、`cargo deny check licenses bans`、`cargo audit`、`cd interop/bpf-schema-go && go test ./...`**
- [ ] **Step 4: 修复本轮新增问题，提交 Cargo.lock 与必要适配并推送 PR**

### Task 5: 汇总与回滚检查

**Files:**
- Modify: 无（只读验证）

- [ ] **Step 1: 核对所有 PR 的测试证据、未验证项和既有基线失败**
- [ ] **Step 2: 确认每个 PR 可独立回滚，不合并存在本轮新增失败的批次**
