# 补充工具：dev-git-merge-dev（合并到 develop 并触发 Jenkins 测试构建）

> 一句话作用：把**当前开发分支**一键合并到测试分支 `develop` 并推送，然后自动触发 Jenkins `test-php-mis` 任务构建，把代码部署到测试环境用于联调/提测验证。
> 定位：属于主流程第 ⑤ 步（编码）与第 ⑥/⑧ 步（测试验证、上线交付）之间的**测试环境发布辅助工具**，合并目标是 `develop`，**不用于、也不替代正式上线 `master` 的发布流程**。

---

## 一、获取与安装

### 方式一：直接用主仓库内置版本（推荐）

该技能本体与脚本已随主仓库 `.agents/skills/` 入库，正常拉取主项目代码即可在以下路径找到：

```text
.agents/skills/dev-git-merge-dev/
├── .gitignore                        # 忽略 local/jenkins-build.env，防 Token 入库
├── SKILL.md                          # 技能定义与触发规则
├── local/
│   └── jenkins-build.env.example     # Jenkins 个人配置模板（可入库）
└── scripts/
    ├── merge-to-develop.ps1          # 合并 + 推送 + 触发 Jenkins 一键主脚本
    └── trigger-jenkins-build.ps1     # Jenkins 触发脚本（合并脚本末尾会自动调用）
```

### 方式二：使用本文档目录下的离线副本

为方便单独分发或拷给其他工具目录，本目录下也放了一份干净副本：

👉 [`../skills/dev-git-merge-dev/`](../skills/dev-git-merge-dev/)

安装方法：把整个 `dev-git-merge-dev` 文件夹复制到自己主项目的 `.agents/skills/` 目录下（若已有同名目录，确认无个人修改后合并覆盖脚本即可）。

> **安全说明**：副本中**不包含** `local/jenkins-build.env`（个人 Jenkins API Token 文件）。首次使用请按下面第二步由本人本机创建，且**永远不要把填好的真实 `jenkins-build.env` 提交到任何 Git 仓库或复制到共享目录**。

## 二、一次性本机配置（Jenkins 自动触发）

不配也能合并代码，只是最后会自动打开 Jenkins 网页让你手动点「Build Now」；配好后可以完全自动触发构建。

1. 在技能目录 `local/` 下复制 `jenkins-build.env.example` 并重命名为 `jenkins-build.env`。
2. 填写以下两个字段：

| 变量 | 填写说明 |
|---|---|
| `JENKINS_USER` | **Jenkins 登录用户名**（英文账号，不是中文显示名），可在浏览器登录 Jenkins 后从头像 URL `/user/你的用户名/` 查看 |
| `JENKINS_API_TOKEN` | 个人 API Token：Jenkins 右上角**头像 → 设置（Configure）→ API Token → 添加新 Token（Add new Token）** 生成后复制 |

默认 Jenkins 地址与任务（一般无需改，模板里已带）：
- 地址：`http://jenkins.ugee.com.cn`
- 任务名：`test-php-mis`
- 手动页面：`http://jenkins.ugee.com.cn/view/test/job/test-php-mis/`

## 三、怎么使用

### 方式 A：直接执行脚本（最简单、最推荐）

确保当前已切到**你要合并的开发分支**，且代码已全部 `git commit`（工作区干净），在仓库根目录 PowerShell 执行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .agents/skills/dev-git-merge-dev/scripts/merge-to-develop.ps1
```

这一个脚本已经串起了**合并 develop + push + 切回原分支 + 触发 Jenkins 全流程**（脚本末尾会自动调用 `trigger-jenkins-build.ps1`），跑完不需要再单独执行触发脚本。

### 方式 B：让 AI 执行（自然语言 / 触发词）

在对话中直接对 AI 说：

- 触发词：`git-merge-dev`、`合并 develop`、`合 develop`、`merge dev`
- 推荐明确指令：

  ```text
  请使用 dev-git-merge-dev 技能，把当前开发分支合并到 develop 并触发 Jenkins 构建。
  请直接运行 merge-to-develop.ps1 脚本执行，不要分步手工执行 git 命令；若有冲突或工作区未提交代码按技能规则中止并告诉我原因。
  ```

> 说明：该技能 `SKILL.md` 里设置了 `disable-model-invocation: true`，即**必须由你明确提出合并指令**才会执行，避免 AI 在后台自动帮你合并推送远程分支。

## 四、脚本内部执行流程与安全保护

`merge-to-develop.ps1` 内置了严格的前置检查和中止逻辑，**任一步不满足立即停，绝不硬闯**：

1. **前置检查（不过直接中止，不改工作区）**
   - 当前分支不能是 `develop`（在 develop 上直接中止，提示先切回开发分支）；
   - 工作区必须完全干净（`git status --porcelain` 为空；有未提交修改、暂存或未跟踪文件一律中止，**绝不自动 `git stash` 或 `checkout`**）；
   - `git fetch origin develop` 成功。
2. **合并与推送**
   - `git checkout develop` → `git pull origin develop`（拉最新测试分支代码）；
   - `git merge {原开发分支} --no-edit`；
   - **若发生冲突**：自动执行 `git merge --abort` 撤销本次合并，并切回原开发分支，然后报错退出（**绝不自动解决冲突，也不把烂摊子留在 develop 上**）；
   - `git push origin develop`：**若 push 失败**，停留在 `develop` 分支并提示手动处理（**绝不自动 force push**）。
3. **切回原分支并触发 Jenkins**
   - 合并推送成功后自动 `git checkout {原开发分支}`，不影响你继续在当前分支改代码；
   - 调用 `trigger-jenkins-build.ps1` 触发构建。**Jenkins 触发失败不影响已完成的代码合并结果**（只打印 `[WARN]` 提示）。

### Jenkins 触发的三级降级策略（`trigger-jenkins-build.ps1`）

| 优先级 | 条件 | 行为 |
|---|---|---|
| 1 | 配了 `JENKINS_API_TOKEN` 和 `JENKINS_USER` | 用 Basic Auth 调 Jenkins `buildWithParameters` 接口自动触发构建 |
| 2 | 没配 Token，但配了 `JENKINS_BUILD_URL`（如带触发 token 的构建链接） | 直接 POST 该 URL 触发 |
| 3 | 前两项都没配，或自动触发接口报错/Token 失效 | **兜底自动在浏览器打开 Jenkins `test-php-mis` 任务页面**，提示你手动点「Build Now」（此兜底算正常完成，不会报错中断） |

## 五、常见提示与处理办法

| 提示 / 现象 | 原因 | 怎么处理 |
|---|---|---|
| `当前已在 develop 分支，请先切换到开发分支后再执行` | 执行前停在 develop | 切回自己的开发分支后重跑 |
| `工作区存在未提交变更，已中止合并（未切换分支、未 stash）` | 有未 commit 的文件 | 先自己 commit 需要合并的代码（确认无需提交的可自行处理），再重跑；不要让 AI 乱 stash |
| `合并到 develop 失败，存在冲突，请先在开发分支解决冲突后再重试` | 你的分支与最新 develop 有冲突 | 脚本已自动 abort 并切回原分支。在原开发分支执行 `git merge origin/develop`（或 rebase），人工解完冲突 commit 后，再重跑合并脚本 |
| `推送 develop 失败，当前停留在 develop 分支` | 远端权限问题，或本地 develop 与远端分叉 | 手动查看提示，处理好后 push 并切回开发分支；**禁止 force push** |
| 浏览器弹出 Jenkins 页面但没自动构建 | 未配置 Token，或 Token 过期/填错 | 手动在页面点「Build Now」即可；若想恢复自动触发，检查 `local/jenkins-build.env` 的用户名和 API Token 是否正确有效 |

## 六、使用纪律小结

- 合并前确认分支上**只包含本次要提测的代码**，避免把半成品或其他不相关功能带进 `develop` 影响别人测试。
- 冲突必须在**自己的开发分支**上预先 merge 最新 `develop` 解决并自测，再跑合并脚本。
- `jenkins-build.env` 含个人凭证，仅限本机使用，不得发给 AI 复述、截图外传或提交 Git；怀疑泄露时及时到 Jenkins 后台吊销重新生成。
