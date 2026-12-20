# manage 前端与站点依赖迁移 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 完成 manage-frontend 的构建链、UI 框架、CodeMirror 6 迁移，以及 manage/website 的依赖升级和构建验证。

**Architecture:** 构建链与 UI 框架分提交，CodeMirror 6 独立提交，确保每一步都能通过 lint、类型检查、单测和生产构建。逻辑优化仅限迁移适配和有测试覆盖的重复封装清理。

**Tech Stack:** Vue 3、Vite、TypeScript、ESLint、Vitest、TDesign、CodeMirror、VuePress。

## Global Constraints

- 使用干净工作树，不覆盖 manage-frontend 当前未提交改动。
- 不使用 `--force` 或跳过 peer 检查伪造安装成功。
- `commitizen`、`crypto-js` 等异常降级项保留当前较高版本。
- CodeMirror 6 与 UI 大版本迁移分开提交，便于独立回滚。

---

### Task 1: 基线与构建链升级

**Files:**
- Modify: `manage-frontend/package.json`、`package-lock.json`、`eslint.config.*`、`tsconfig*.json`、`vite.config.*`、`vitest.*.mts`
- Modify: 仅由 lint/typecheck/test/build 证据指出的源码与测试

- [ ] **Step 1: 在干净工作树运行 `npm ci`、`npm run lint`、`npm run typecheck`、`npm test`、`npm run build`，记录基线**
- [ ] **Step 2: 升级 Vite 8、TypeScript 7、ESLint 10、Vitest 5、coverage、jsdom、Vue/plugin-vue、Vue/TS 类型与插件**

```bash
npm install -D vite@^8.4.4 typescript@~7.1.2 eslint@^10.17.0 vitest@^5.1.2 @vitest/coverage-v8@^5.1.2 jsdom@^31.3.0 @vitejs/plugin-vue@^6.1.2 @vitejs/plugin-vue-jsx@^5.1.8 @typescript-eslint/eslint-plugin@^8.76.0 @typescript-eslint/parser@^8.76.0 @vue/compiler-sfc@^3.5.48 vue-tsc@^3.4.3 prettier@^3.10.3
npm install vue@^3.5.48 pinia@^4.1.1 vue-router@^5.7.6 highlight.js@^11.13.0 markdown-it@^14.3.4
```

- [ ] **Step 3: 将旧 eslintrc 配置迁移到当前 ESLint 支持的配置格式，修复配置和类型错误**
- [ ] **Step 4: 重新运行 lint、typecheck、单测、构建并提交构建链迁移**

### Task 2: TDesign 与运行时依赖迁移

**Files:**
- Modify: `package.json`、`package-lock.json`
- Modify: 仅由组件 API/测试证据指出的 `src/**`

- [ ] **Step 1: 执行 UI 依赖升级**

```bash
npm install @tdesign-vue-next/chat@^0.7.0 tdesign-vue-next@^1.21.1 tdesign-icons-vue-next@^0.4.12 markdown-it@^15.1.1 protobufjs@^8.8.1
```

- [ ] **Step 2: 处理组件 API、样式、markdown 和 protobuf 适配；为行为修复补测试**
- [ ] **Step 3: 运行 lint、typecheck、单测、`test:repository`、`test:operations`、`build` 并提交**

### Task 3: CodeMirror 6 独立迁移

**Files:**
- Modify: `package.json`、`package-lock.json`
- Modify: CodeMirror 使用点及其测试（以 `grep -R "codemirror" src` 的实际结果为准）

**Interfaces:**
- Consumes: 当前仓库的编辑器封装与测试。
- Produces: 不依赖 CodeMirror 5/`codemirror-editor-vue3` 的编辑器实现。

- [ ] **Step 1: 列出所有 CodeMirror 使用点，记录语言模式、事件、只读和主题行为**
- [ ] **Step 2: 移除 v5 依赖，安装 CodeMirror 6 核心与所需语言包；在现有封装内完成迁移，不重写无关页面**
- [ ] **Step 3: 为编辑器初始化、内容变更、只读和销毁补充/更新测试**
- [ ] **Step 4: 运行编辑器相关测试、全量单测、typecheck、lint、build 和关键页面冒烟，独立提交**

### Task 4: manage/website 与最终验证

**Files:**
- Modify: `manage/website/package.json`、`package-lock.json`
- Modify: 仅由构建证据指出的站点配置

- [ ] **Step 1: 运行 `npm outdated`，升级 VuePress/Vite 兼容版本并执行 `npm ci && npm run build`**
- [ ] **Step 2: 在 manage 仓运行 `bash scripts/ci/selftest.sh`，在前端仓运行 `npm run check:docs`**
- [ ] **Step 3: 核对登录、告警、终端和编辑器页面冒烟结果，分提交推送并创建 PR**
