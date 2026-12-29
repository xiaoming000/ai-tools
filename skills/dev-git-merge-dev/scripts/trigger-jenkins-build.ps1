# Trigger Jenkins build after merge to develop
$ErrorActionPreference = 'Stop'

function Open-JobPageFallback {
    param([string]$JobPage)
    if ($JobPage) {
        Write-Host 'Fallback: open Jenkins job page for manual build'
        Start-Process $JobPage
        Write-Host '[WARN] Please click Build Now in the browser' -ForegroundColor Yellow
        return $true
    }
    return $false
}

function Test-JenkinsBuildQueued {
    param([string]$Content)
    return $Content -match '/queue/item/\d+'
}

function Invoke-JenkinsBuildWithApiToken {
    param(
        [string]$BaseUrl,
        [string]$User,
        [string]$ApiToken,
        [string]$JobName
    )

    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'

    $pair = "${User}:${ApiToken}"
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($pair)
    $basic = [System.Convert]::ToBase64String($bytes)
    $headers = @{ Authorization = "Basic $basic" }
    $session = New-Object Microsoft.PowerShell.Commands.WebRequestSession

    $jobUri = "$BaseUrl/job/$JobName/"
    Write-Host "Open Jenkins job session: $jobUri"
    Invoke-WebRequest -Uri $jobUri -Headers $headers -WebSession $session -UseBasicParsing | Out-Null

    $buildUri = "${jobUri}buildWithParameters"
    Write-Host "Trigger Jenkins build (API Token): $buildUri"
    try {
        $resp = Invoke-WebRequest -Uri $buildUri -Method Post -Headers $headers -WebSession $session `
            -UseBasicParsing -Body ''
        if ($resp.StatusCode -eq 201 -or (Test-JenkinsBuildQueued -Content $resp.Content)) {
            return
        }
    } catch {
        $content = $null
        if ($_.Exception.Response) {
            $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
            $content = $reader.ReadToEnd()
            $reader.Close()
        }
        if (Test-JenkinsBuildQueued -Content $content) { return }
        if ($_.ErrorDetails.Message -and (Test-JenkinsBuildQueued -Content $_.ErrorDetails.Message)) { return }
        throw
    } finally {
        $ErrorActionPreference = $prevEap
    }
}

$repoRoot = git rev-parse --show-toplevel 2>$null
if (-not $repoRoot) {
    Write-Host '[ERROR] Not inside a git repository' -ForegroundColor Red
    exit 1
}

$skillRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$envFile = Join-Path $skillRoot 'local/jenkins-build.env'

$config = @{
    BaseUrl = 'http://jenkins.ugee.com.cn'
    User = $null
    ApiToken = $null
    JobName = 'test-php-mis'
    BuildUrl = $null
    JobPage = $null
}

if (Test-Path $envFile) {
    Get-Content $envFile -Encoding UTF8 | ForEach-Object {
        $line = $_.Trim()
        if ($line -match '^\s*#' -or $line -eq '') { return }
        if ($line -match '^JENKINS_BASE_URL=(.+)$') { $config.BaseUrl = $Matches[1].Trim().Trim('"').TrimEnd('/') }
        if ($line -match '^JENKINS_USER=(.+)$') { $config.User = $Matches[1].Trim().Trim('"') }
        if ($line -match '^JENKINS_API_TOKEN=(.+)$') { $config.ApiToken = $Matches[1].Trim().Trim('"') }
        if ($line -match '^JENKINS_JOB_NAME=(.+)$') { $config.JobName = $Matches[1].Trim().Trim('"') }
        if ($line -match '^JENKINS_BUILD_URL=(.+)$') { $config.BuildUrl = $Matches[1].Trim().Trim('"') }
        if ($line -match '^JENKINS_JOB_PAGE=(.+)$') { $config.JobPage = $Matches[1].Trim().Trim('"') }
    }
}

if ($config.ApiToken) {
    if (-not $config.User) {
        Write-Host '[ERROR] JENKINS_API_TOKEN is set but JENKINS_USER is missing' -ForegroundColor Red
        Write-Host '        Copy local/jenkins-build.env.example to local/jenkins-build.env and fill JENKINS_USER'
        if (Open-JobPageFallback -JobPage $config.JobPage) { exit 0 }
        exit 1
    }

    try {
        Invoke-JenkinsBuildWithApiToken -BaseUrl $config.BaseUrl -User $config.User `
            -ApiToken $config.ApiToken -JobName $config.JobName
        Write-Host '[OK] Jenkins build requested' -ForegroundColor Green
        exit 0
    } catch {
        $status = $null
        if ($_.Exception.Response) { $status = [int]$_.Exception.Response.StatusCode }
        Write-Host "[ERROR] API Token trigger failed (status: $status): $($_.Exception.Message)" -ForegroundColor Red
        if (Open-JobPageFallback -JobPage $config.JobPage) { exit 0 }
        exit 1
    }
}

if ($config.BuildUrl) {
    Write-Host "Trigger Jenkins build (build URL): $($config.BuildUrl)"
    try {
        Invoke-WebRequest -Uri $config.BuildUrl -Method Post -UseBasicParsing | Out-Null
        Write-Host '[OK] Jenkins build requested' -ForegroundColor Green
        exit 0
    } catch {
        $status = $null
        if ($_.Exception.Response) { $status = [int]$_.Exception.Response.StatusCode }
        Write-Host "[ERROR] Build URL trigger failed (status: $status): $($_.Exception.Message)" -ForegroundColor Red
        if (Open-JobPageFallback -JobPage $config.JobPage) { exit 0 }
        exit 1
    }
}

if ($config.JobPage) {
    Write-Host "Open Jenkins job page: $($config.JobPage)"
    Start-Process $config.JobPage
    Write-Host '[WARN] Please click Build Now in the browser' -ForegroundColor Yellow
    exit 0
}

Write-Host '[WARN] Jenkins not configured.' -ForegroundColor Yellow
Write-Host '       Copy local/jenkins-build.env.example to local/jenkins-build.env'
Write-Host '       and fill JENKINS_USER + JENKINS_API_TOKEN'
exit 0
