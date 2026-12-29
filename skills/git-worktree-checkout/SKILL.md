---
name: git-worktree-checkout
description: |
  在当前 IDE 工作区（主仓库目录）一键切换到指定 git 分支；自动处理 worktree 占用（push 未推送提交、释放 worktree、checkout）。
  用户说「切换分支 / 切分支 / checkout / 换分支 / 切到 X / 切换到该分支 / worktree 合并并切换 / 更新合并到分支」时**立即**使用本 skill，**禁止**只解释 worktree 冲突让用户手动开目录。
  触发词：切换分支、切分支、checkout、换分支、git checkout、worktree、切换到、切到、git-worktree-checkout。
---

# Git 分支切换（git-worktree-checkout）

**收到切换分支请求后，第一步就执行脚本，不要先 `git worktree list` 长篇分析。**

## 一键命令（默认路径）

在仓库根目录执行（`{branch}` 为目标分支名，可带或不带 `origin/` 前缀）：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .agents/skills/git-worktree-checkout/scripts/switch-branch.ps1 {branch}
```

示例：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .agents/skills/git-worktree-checkout/scripts/switch-branch.ps1 feature/xm/notification-service
```

## 脚本行为（无需重复手工）

1. 已在目标分支 → 直接汇报
2. 主工作区有未提交文件 → **停止**，提示先 commit/stash（主工作区不能丢改动）
3. 目标分支被其他 worktree 占用 → **必须合并并释放**，禁止停下来只解释占用：
   - worktree 有未提交变更 → Agent 在该 worktree **立即提交**（视为切换流程的一部分，不必再问用户确认）→ 再执行脚本
   - worktree 干净且 ahead → 脚本 **push**
   - `git worktree remove` 释放占用 → 主仓库 `checkout`
4. 本地无分支 → 从 `origin/{branch}` 创建并切换
5. 切换后 fast-forward 到 origin（可 ff 时）

脚本本身不自动 `git commit`；未提交改动由 Agent 先提交，再重跑脚本完成 push/remove/checkout。

## 用户说「切换到分支」或「worktree 更新合并到分支并切换」

同一套流程：占用该分支的 worktree 先提交（若脏）→ push（若 ahead）→ 释放 worktree → 主仓库 checkout。不要拆成多轮对话，不要让用户手动开 worktree 目录。

## 禁止事项

- 禁止在「用户明确要求切换主工作区分支」时，仅回复「请打开 xxx-worktree 目录」
- 禁止未经确认 `git push --force` / `git worktree remove --force`
- 禁止修改 git config
- 有未提交变更时禁止 `--force` 释放 worktree

## 与 AGENTS.md 的关系

- **开发改代码**且未要求切换工作区 → 仍用 worktree 并行开发
- **用户明确要求切换当前 IDE 分支** → 本 skill 优先，覆盖「禁止 checkout」限制

## 失败汇报

说明失败阶段（未提交变更 / push 失败 / checkout 失败）及当前分支；给出一条可执行的下一步命令。
