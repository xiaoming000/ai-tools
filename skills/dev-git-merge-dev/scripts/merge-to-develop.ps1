# 将当前开发分支合并到 develop 并 push，随后触发 Jenkins 构建。
# 工作区存在未提交变更时立即中止，不 checkout、不 stash、不继续任何后续步骤。

$ErrorActionPreference = 'Stop'

function Exit-WithError([string]$Message) {
    Write-Host "[ABORT] $Message" -ForegroundColor Red
    exit 1
}

$repoRoot = git rev-parse --show-toplevel 2>$null
if (-not $repoRoot) {
    Exit-WithError '当前目录不是 git 仓库。'
}
Set-Location $repoRoot

$sourceBranch = git branch --show-current
if (-not $sourceBranch) {
    Exit-WithError '无法获取当前分支。'
}
if ($sourceBranch -eq 'develop') {
    Exit-WithError '当前已在 develop 分支，请先切换到开发分支后再执行。'
}

$dirty = git status --porcelain
if ($dirty) {
    Write-Host '[ABORT] 工作区存在未提交变更，已中止合并（未切换分支、未 stash）。' -ForegroundColor Red
    Write-Host '请先提交或暂存后再执行。未提交文件：' -ForegroundColor Yellow
    git status --short
    exit 1
}

Write-Host "源分支: $sourceBranch"

git fetch origin develop
if ($LASTEXITCODE -ne 0) {
    Exit-WithError '拉取 origin/develop 失败。'
}

git checkout develop
if ($LASTEXITCODE -ne 0) {
    Exit-WithError '切换到 develop 失败。'
}

git pull origin develop
if ($LASTEXITCODE -ne 0) {
    git checkout $sourceBranch 2>$null | Out-Null
    Exit-WithError '拉取最新 develop 失败。'
}

$mergeOutput = git merge $sourceBranch --no-edit 2>&1
$mergeExit = $LASTEXITCODE
Write-Host $mergeOutput

if ($mergeExit -ne 0 -or ($mergeOutput -match 'CONFLICT')) {
    git diff --name-only --diff-filter=U 2>$null
    git merge --abort 2>$null | Out-Null
    git checkout $sourceBranch 2>$null | Out-Null
    Exit-WithError '合并到 develop 失败，存在冲突，请先在开发分支解决冲突后再重试。'
}

git push origin develop
if ($LASTEXITCODE -ne 0) {
    Exit-WithError '推送 develop 失败，当前停留在 develop 分支，请手动处理后切回开发分支。'
}

git checkout $sourceBranch
if ($LASTEXITCODE -ne 0) {
    Exit-WithError "develop 已推送，但切回 $sourceBranch 失败，请手动 checkout。"
}

Write-Host '[OK] 已合并并推送 develop，已切回' $sourceBranch -ForegroundColor Green

$jenkinsScript = Join-Path $PSScriptRoot 'trigger-jenkins-build.ps1'
if (Test-Path $jenkinsScript) {
    & $jenkinsScript
    if ($LASTEXITCODE -ne 0) {
        Write-Host '[WARN] Jenkins 构建触发失败，不影响合并结果。' -ForegroundColor Yellow
    }
} else {
    Write-Host '[WARN] 未找到 Jenkins 触发脚本，跳过构建触发。' -ForegroundColor Yellow
}
