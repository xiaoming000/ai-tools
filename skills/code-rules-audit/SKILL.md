---
name: code-rules-audit
description: 项目规范符合性检查
---

# 代码与规范符合性审查（git 范围 + .agents/rules）

## 目标

在修改或交付前，确认变更代码是否遵守 [AGENTS.md](../../AGENTS.md)、[`.agents/rules/`](../../rules/) 中的分层、命名、前后端等约定。审查结束后必须给出**问题清单**与**逐条更新方案**（可落实到文件/行或具体改法），使用简体中文。

## 范围判定（先执行，二选一）

1. **工作区有未提交内容**（含已暂存、未暂存、未跟踪）  
   - 审查对象：`git diff`（已跟踪文件的未暂存 + 已暂存）、以及 `git status` 中列出的**新文件**（直接读文件内容）。  
   - 若只关心已跟踪变更，可说明；默认新文件也纳入。

2. **工作区相对 HEAD 无差异且无非跟踪的新文件**（或用户明确要求与 master 对比时）  
   - 主分支名：优先 `master`；若本地无 `master` 分支，再试 `main`。  
   - 对比方式：`git diff master...HEAD`（三点语法，比 merge-base 更稳妥）或等价地对比合并基。  
   - 若当前即 master/main 且本地无未提交，差异可能为空：如实说明「无待审差异」，不强行罗列问题。

**常用命令**（在仓库根目录执行）：

```bash
git status --porcelain
git diff --stat
git diff
git diff --cached
# 工作区干净时：
git rev-parse --verify master 2>/dev/null || git rev-parse --verify main
git diff master...HEAD --stat
git diff master...HEAD
```

## 必读的规则入口

- [AGENTS.md](../../AGENTS.md)（最小更新原则、必须检查 rules 等总要求）
- [project-overview.md](../../rules/project-overview.md)（分层、技术栈、改功能时的定位原则）
- [naming-conventions.md](../../rules/naming-conventions.md)（类名/方法/变量/目录等，多为 alwaysApply）

## 按变更路径选读（按需、避免通读全库）

| 变更路径特征 | 优先打开的规范 |
|-------------|-----------------|
| `*/controller/*.php` | [backend/controller.mdc](../../rules/backend/controller.mdc) |
| `*/service/*.php` | [backend/service.mdc](../../rules/backend/service.mdc) |
| `*/repository/*.php` | [backend/repository.mdc](../../rules/backend/repository.mdc) |
| `*/model/*.php` | [backend/model.mdc](../../rules/backend/model.mdc) |
| 视图、模板、后台页 | [views/view-template.md](../../rules/views/view-template.md) |
| `public/assets/js`、RequireJS 后台脚本 | [views/frontend-requirejs.md](../../rules/views/frontend-requirejs.md) |
| 跨层/通用写法 | [common-patterns.md](../../rules/common-patterns.md) |

若单次变更同时涉及多层，应分别对照对应 mdc，并检查是否违反 `project-overview` 中的分层边界（如 Controller 内写复杂 SQL 等）。

## 审查关注面（在规则之上做结构化核对）

- **分层**：Controller / Service / Repository / Model 职责是否与规范一致，是否越层。  
- **命名**：与 naming-conventions、各层 mdc 是否一致。  
- **安全与数据**：用户输入、SQL 拼接、敏感逻辑是否在合适层级处理（细则以具体 mdc 为准）。  
- **最小变更**：与本次需求无关的行为是否被带入（见 AGENTS.md）。  
- **与规则显式矛盾处**：在报告中必须引用对应规则文件或条款摘要。

## 输出格式（必须遵守）

用简体中文，分两部分：

### 1. 审查范围说明

- 未提交 / 相对 `master`（或 `main`）  
- 涉及的文件列表（可来自 `git diff --name-only` 或新文件路径）

### 2. 问题与更新方案

**必须使用有序列表**（`1. 2. 3.`）逐条列出，**禁止使用表格**。无问题时写一条说明：如「未发现与 `.agents/rules` 明显冲突」，并仍可给出需人工确认的项。

每条对应一个问题，**同一条内**依次写明（可用加粗小标题 + 换行，或该条下的子项目符号，任选其一保持全篇统一）：

- **需要更新的地方**：文件路径、行号或关键片段、违反的约定（可引用具体规则文件）。  
- **更新方案**：可执行改法；须能落地（如「提取到 Service 方法 x」「入参由 y 校验」「按 `controller.mdc` 中 …」），禁止空泛的「注意规范」。

**示例（结构示意）：**

1. **需要更新的地方**：`application/foo/Bar.php` 第 12 行附近；在 Controller 中直接拼接 SQL，违反 `project-overview` 与 `controller.mdc` 的分层要求。  
   **更新方案**：将查询迁入对应 `Repository` / `Service`，Controller 只传筛选条件并调用服务方法。

2. **需要更新的地方**：`…`  
   **更新方案**：`…`

## 反模式

- 未先确定审查范围就泛泛读规则。  
- 工作区有未提交代码却跳过未提交、直接去比 master。  
- 不读与路径匹配的 mdc，只凭经验猜项目约定。  
- 输出无文件/无行动项的笼统结论。  

## 与「生成代码」类任务配合

在实现新功能前后，若用户要求「按本 skill 过一遍」：先按本 skill 定范围、读规则、再对照 diff/文件**用有序列表**输出「需要更新的地方」与「更新方案」；修完后再可重复本流程做二次确认。
