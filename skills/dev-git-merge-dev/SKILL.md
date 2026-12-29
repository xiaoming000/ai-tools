---
name: dev-git-merge-dev
description: |
  将当前开发分支合并到 develop 并 push，随后自动触发 Jenkins test-php-mis 测试构建。
  触发词：git-merge-dev、合并 develop、合 develop、merge dev。
disable-model-invocation: true
---

# 合并开发分支到 develop

将当前开发分支代码合并到测试分支 `develop`。合并前先拉取最新 `develop`；若合并冲突则中止并提示失败；合并成功后推送到远程，并触发 Jenkins 构建。

## 执行方式（推荐）

优先执行脚本（内置全部前置检查与中止逻辑）：

```powershell
.agents/skills/dev-git-merge-dev/scripts/merge-to-develop.ps1
```

## 前置检查（**任一项不满足立即中止，不得继续**）

1. 记录当前分支为 `{source_branch}`：`git branch --show-current`
2. 若 `{source_branch}` 为 `develop`，**立即中止**并提示：**当前已在 develop 分支，请先切换到开发分支后再执行**
3. **工作区必须干净**：`git status --porcelain` 输出必须为空
   - 若有**任何**未提交变更（含已修改、未跟踪、已暂存），**立即中止**
   - **禁止** `git stash`、**禁止** `git checkout`、**禁止**执行后续任何步骤
   - 提示：**工作区存在未提交变更，请先提交或暂存后再执行**
   - 建议列出：`git status --short`
4. 确认远程存在 `develop`：`git fetch origin develop`
   - 若 fetch 失败，**立即中止**并输出错误信息

## 合并流程

**仅在前置检查全部通过后**按顺序执行；任一步失败则立即停止，不得继续后续步骤：

1. 切换到 `develop`：`git checkout develop`
2. 拉取最新 `develop`：`git pull origin develop`
3. 合并开发分支：`git merge {source_branch} --no-edit`
4. 若合并出现冲突（命令非 0 退出，或输出含 `CONFLICT`）：
   - 执行 `git merge --abort` 撤销合并
   - 执行 `git checkout {source_branch}` 切回原分支
   - **停止执行**，明确提示：**合并到 develop 失败，存在冲突，请先在开发分支解决冲突后再重试**
   - 列出冲突文件（如有）：`git diff --name-only --diff-filter=U`（在 abort 前若可获取则输出）
5. 合并成功后推送：`git push origin develop`
   - 若 push 失败，停留在 `develop` 分支，提示 push 失败原因，**不要**自动 force push
6. 切回原开发分支：`git checkout {source_branch}`
7. **触发 Jenkins 构建**：
   - 执行：`.agents/skills/dev-git-merge-dev/scripts/trigger-jenkins-build.ps1`
   - 触发失败**不影响**合并结果，但须在汇报中说明 Jenkins 触发状态

## 目录结构（本机 Skill 套件，不提交 git）

```
.agents/skills/dev-git-merge-dev/
├── .gitignore
├── SKILL.md
├── local/
│   ├── jenkins-build.env.example   # 配置模板
│   └── jenkins-build.env           # 个人配置（含 Token）
└── scripts/
    ├── merge-to-develop.ps1      # 合并主流程（推荐）
    └── trigger-jenkins-build.ps1
```

## 本机 Jenkins 配置（每人一次性）

配置文件路径：

```
.agents/skills/dev-git-merge-dev/local/jenkins-build.env
```

首次使用：

1. 在 `local/` 目录下复制：`jenkins-build.env.example` → `jenkins-build.env`
2. 填入 `JENKINS_USER`（**登录用户名**，不是中文显示名；见 URL `/user/用户名/`）
3. 填入 `JENKINS_API_TOKEN`（获取路径：**Jenkins 头像 → 设置 → API Token → 添加新 Token**）

`jenkins-build.env.example` 可提交 git；`local/jenkins-build.env` 含个人 Token，已在 `.gitignore` 中忽略。

必填项：

| 变量 | 说明 |
|------|------|
| `JENKINS_USER` | Jenkins 登录名，如 `xiaoxiaoming` |
| `JENKINS_API_TOKEN` | 个人 API Token（Jenkins 头像 → 设置 → API Token） |

## 完成汇报

- **成功**：说明已从 `{source_branch}` 合并到 `develop`、已完成 `git push origin develop`、Jenkins 触发结果，当前已切回 `{source_branch}`
- **失败**：说明失败阶段（拉取 / 合并冲突 / 推送）及原因，并说明当前所在分支

## 约束

- **工作区有未提交代码时必须直接中止**，不得 stash、不得 checkout、不得继续合并
- 仅使用常规 git 命令，禁止 `git push --force`
- 禁止跳过冲突或自动解决冲突
- 禁止修改 git config
- 合并过程中不要提交与本次合并无关的代码变更
