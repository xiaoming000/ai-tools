param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Branch,
    [switch]$SkipPush
)

# git 在 stderr 打 redirect warning 时，Stop 会当成 NativeCommandError 中断
$ErrorActionPreference = 'Continue'

function Normalize-Path([string]$Path) {
    if ([string]::IsNullOrWhiteSpace($Path)) { return '' }
    return ([System.IO.Path]::GetFullPath($Path.Trim())).TrimEnd('\')
}

function Get-RepoRoot {
    $root = git rev-parse --show-toplevel 2>$null
    if (-not $root) { throw 'Not a git repository.' }
    return (Normalize-Path $root)
}

function Test-WorkingTreeClean([string]$Path) {
    Push-Location $Path
    try {
        return [string]::IsNullOrWhiteSpace((git status --porcelain))
    } finally {
        Pop-Location
    }
}

function Get-WorktreePathForBranch([string]$RepoRoot, [string]$BranchName) {
    $lines = git -C $RepoRoot worktree list
    foreach ($line in $lines) {
        if ($line -match ' \[([^\]]+)\]$') {
            $wtBranch = $Matches[1]
            $wtPath = Normalize-Path (($line -split '\s+', 2)[0])
            if ($wtBranch -eq $BranchName) {
                return $wtPath
            }
        }
    }
    return $null
}

function Push-BranchIfAhead([string]$Path, [string]$BranchName) {
    Push-Location $Path
    try {
        git fetch origin $BranchName 1>$null 2>$null
        $statusLine = (git status -sb | Select-Object -First 1)
        if ($statusLine -match '\[ahead (\d+)\]') {
            Write-Host "Pushing $BranchName ($($Matches[1]) commits ahead)..."
            git push origin $BranchName
            if ($LASTEXITCODE -ne 0) { throw "git push failed with exit $LASTEXITCODE" }
        }
    } finally {
        Pop-Location
    }
}

$RepoRoot = Get-RepoRoot
Set-Location $RepoRoot

$Branch = $Branch.Trim()
if ($Branch -match '^origin/(.+)$') { $Branch = $Matches[1] }

$current = git branch --show-current
if ($current -eq $Branch) {
    Write-Host "Already on branch $Branch"
    git log -1 --oneline
    exit 0
}

if (-not (Test-WorkingTreeClean $RepoRoot)) {
    throw 'Main worktree has uncommitted changes. Commit or stash first.'
}

$lockedPath = Get-WorktreePathForBranch $RepoRoot $Branch
if ($lockedPath -and ($lockedPath -ne $RepoRoot)) {
    Write-Host "Branch locked by worktree: $lockedPath"
    if (-not (Test-WorkingTreeClean $lockedPath)) {
        throw "Worktree has uncommitted changes: $lockedPath"
    }
    if (-not $SkipPush) {
        Push-BranchIfAhead $lockedPath $Branch
    }
    Write-Host 'Removing worktree...'
    git worktree remove $lockedPath
}

git fetch origin $Branch 1>$null 2>$null

$hasLocal = $false
git show-ref --verify --quiet "refs/heads/$Branch"
if ($LASTEXITCODE -eq 0) { $hasLocal = $true }

if (-not $hasLocal) {
    git show-ref --verify --quiet "refs/remotes/origin/$Branch"
    if ($LASTEXITCODE -eq 0) {
        git checkout -b $Branch "origin/$Branch"
    } else {
        git checkout $Branch
    }
} else {
    git checkout $Branch
}
if ($LASTEXITCODE -ne 0) { throw "git checkout failed with exit $LASTEXITCODE" }

git fetch origin $Branch 1>$null 2>$null
git merge --ff-only "origin/$Branch" 2>&1 | Out-Null

Write-Host "Switched to $Branch"
git status -sb
git log -1 --oneline
