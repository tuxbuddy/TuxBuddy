# bianque 与 ark 依赖升级 Implementation Plan

> **适用范围更新（2026-12-21）**　本文保留原依赖评估与当时的工作区快照。扁鹊项目已删除，涉及它的步骤已取消。Ark 由 [tuxbuddy/ark](https://github.com/tuxbuddy/ark) 独立维护，按[当前实施基线](../../specs/2026-12-19-cmdb-ark-design.md)执行。

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在独立工作树完成 bianque 的 Go/Web 依赖与大版本迁移，并在不提交他人源码的前提下完成 ark 的独立依赖验证。

**Architecture:** bianque 的 Go 与 Web 分开提交，Web 按构建链、React/antd 运行时两步推进；ark 只在隔离副本生成补丁和验证记录。

**Tech Stack:** Go、React 19、antd 6、Vite 8、TypeScript 7、pnpm、Vitest。

## Global Constraints

- 不覆盖 bianque 当前未提交改动；所有工作基于远端干净引用。
- 不使用 `--force` 或跳过 peer 检查伪造成功。
- ark 不代提交未跟踪源码；只输出补丁和验证结果。

---

### Task 1: bianque 基线与 Go 依赖

**Files:**
- Modify: `go.mod`、`go.sum`
- Modify: 仅由编译/测试证据指出的 Go 源码与测试

- [ ] **Step 1: 在干净工作树运行 `go test ./...`、`go vet ./...`，记录基线**
- [ ] **Step 2: 枚举直接模块并逐个 `go get <module>@<version>`，随后 `go mod tidy`；间接依赖不单独追最新**
- [ ] **Step 3: 运行 `go test ./...`、`go vet ./...`、变更包 `go test -race` 和构建，修复本轮新增失败并提交**

### Task 2: bianque/web 构建链与运行时迁移

**Files:**
- Modify: `web/package.json`、`web/pnpm-lock.yaml`、`web/eslint.config.*`、`web/tsconfig*.json`、`web/vite.config.*`
- Modify: 仅由 lint/typecheck/test/build 证据指出的 `web/src/**`

- [ ] **Step 1: 使用仓内 CI 对应的 pnpm 版本运行 `pnpm install --frozen-lockfile`、`pnpm lint`、`pnpm test`、`pnpm build`，记录基线**
- [ ] **Step 2: 升级 Vite 8、TypeScript 7、ESLint 10、@vitejs/plugin-react、jsdom、vitest 与类型包，恢复构建链**
- [ ] **Step 3: 升级 React 19、React DOM 19、antd 6、icons 6、@ant-design/x、markdown 10、zustand 5.1 等运行时依赖**

```bash
pnpm add react@^19.3.1 react-dom@^19.3.1 antd@^6.7.4 @ant-design/icons@^6.3.4 @ant-design/x@^2.10.0 @ant-design/x-markdown@^2.10.0 react-markdown@^10.1.0 zustand@^5.1.0
pnpm add -D @types/react@^19.3.4 @types/react-dom@^19.3.0 @types/node@^26.6.12 vite@^8.4.4 @vitejs/plugin-react@^6.3.1 typescript@~7.1.2 eslint@^10.17.0 @eslint/js@^10.0.1 typescript-eslint@^8.76.0 jsdom@^31.3.0
```

- [ ] **Step 4: 处理 React/antd API、类型、样式和测试适配；运行 lint、单测、build 并分构建链/运行时提交**

### Task 3: ark 独立验证

**Files:**
- Create: 临时副本中的 `go.mod`、`go.sum` 依赖补丁（不提交 ark 源码）
- Test: 临时副本中的 Go 测试

**Interfaces:**
- Produces: ark 可应用依赖补丁、测试输出和仍无基线提交的说明。

- [ ] **Step 1: 将 ark 复制到独立临时目录，运行 `go test ./...`、`go vet ./...` 记录基线**
- [ ] **Step 2: 只升级直接模块并 `go mod tidy`，重新运行测试和 `go build ./...`**
- [ ] **Step 3: 导出 go.mod/go.sum 补丁和验证结果；不把 ark 未跟踪源码加入任何提交**

### Task 4: 最终验证

- [ ] **Step 1: 运行 bianque 仓内文档/CI 门禁和跨仓 `check-release-consistency.py`**
- [ ] **Step 2: 核对 bianque Go/Web PR 与 ark 补丁均可独立应用、回滚，列出未验证项**
