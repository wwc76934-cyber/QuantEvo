<#
.SYNOPSIS
  QuantEvo 量化研究 Agent 客户端一键启动脚本（Windows PowerShell）
.DESCRIPTION
  检查本地 Python / Node 依赖（不重复安装），启动本机回环 FastAPI 服务（127.0.0.1:8765）并自动打开浏览器。
  严格隔离 P05-O 研究主线与账本；默认以离线档案与零费用草稿模式启动。
.PARAMETER Port
  本地服务端口（默认 8765，仅监听 127.0.0.1）
.PARAMETER Stop
  停止正在运行的 QuantEvo 客户端服务
.PARAMETER NoBrowser
  启动服务但不自动打开浏览器
#>
param(
    [int]$Port = 8765,
    [switch]$Stop,
    [switch]$NoBrowser,
    [switch]$Rebuild
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PidFile = Join-Path $RepoRoot "apps\server\data\server.pid"
$ClientDir = Join-Path $RepoRoot "apps\client"
$DistIndex = Join-Path $ClientDir "dist\index.html"

if ($Stop) {
    if (Test-Path $PidFile) {
        $savedPid = (Get-Content $PidFile -ErrorAction SilentlyContinue).Trim()
        if ($savedPid -and (Get-Process -Id $savedPid -ErrorAction SilentlyContinue)) {
            Stop-Process -Id $savedPid -Force
            Write-Host "[QuantEvo] 已停止本地客户端服务 (PID=$savedPid)。" -ForegroundColor Green
        }
        Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
    } else {
        Write-Host "[QuantEvo] 未发现运行中的 PID 记录。" -ForegroundColor Yellow
    }
    exit 0
}

# 1. Locate Python environment (prefer existing QuantEvo venv, never modify system config)
$PythonCandidates = @(
    (Join-Path $RepoRoot ".lab\env\Scripts\python.exe"),
    "D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe",
    (Get-Command python -ErrorAction SilentlyContinue | ForEach-Object Source)
)
$PythonExe = $PythonCandidates | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $PythonExe) {
    Write-Host "[QuantEvo] 未找到 Python 3.11+ 环境。请先配置项目虚拟环境或安装 Python。" -ForegroundColor Red
    exit 1
}

# 2. Verify FastAPI & Uvicorn without forcing reinstall
& $PythonExe -c "import fastapi, uvicorn" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "[QuantEvo] 检测到当前 Python 环境缺少 fastapi/uvicorn，请执行：" -ForegroundColor Yellow
    Write-Host "  `"$PythonExe`" -m pip install fastapi uvicorn" -ForegroundColor Cyan
    exit 1
}

# 3. Build frontend only if dist is missing or -Rebuild is specified
if ($Rebuild -or -not (Test-Path $DistIndex)) {
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
        Write-Host "[QuantEvo] 缺少前端构建产物且未找到 Node.js/npm。请先安装 Node.js 20+ 后重试。" -ForegroundColor Red
        exit 1
    }
    Push-Location $ClientDir
    try {
        if (-not (Test-Path (Join-Path $ClientDir "node_modules"))) {
            Write-Host "[QuantEvo] 首次初始化前端依赖 (npm install)..." -ForegroundColor Cyan
            npm install --no-audit --no-fund
        }
        Write-Host "[QuantEvo] 构建前端静态资源 (npm run build)..." -ForegroundColor Cyan
        npm run build
    } finally {
        Pop-Location
    }
}

# 4. Stop stale instance if PID file exists
if (Test-Path $PidFile) {
    $oldPid = (Get-Content $PidFile -ErrorAction SilentlyContinue).Trim()
    if ($oldPid -and (Get-Process -Id $oldPid -ErrorAction SilentlyContinue)) {
        Write-Host "[QuantEvo] 检测到旧实例 (PID=$oldPid)，正在重启..." -ForegroundColor Yellow
        Stop-Process -Id $oldPid -Force -ErrorAction SilentlyContinue
        Start-Sleep -Milliseconds 400
    }
}

$DataDir = Join-Path $RepoRoot "apps\server\data"
New-Item -ItemType Directory -Force -Path $DataDir | Out-Null
$LogOut = Join-Path $DataDir "server.stdout.log"
$LogErr = Join-Path $DataDir "server.stderr.log"

Write-Host "[QuantEvo] 启动本地服务 http://127.0.0.1:$Port ..." -ForegroundColor Cyan
$proc = Start-Process -FilePath $PythonExe `
    -ArgumentList "-m", "uvicorn", "apps.server.main:app", "--host", "127.0.0.1", "--port", "$Port" `
    -WorkingDirectory $RepoRoot `
    -RedirectStandardOutput $LogOut `
    -RedirectStandardError $LogErr `
    -WindowStyle Hidden `
    -PassThru

Set-Content -Path $PidFile -Value $proc.Id

# 5. Wait for health check
$Url = "http://127.0.0.1:$Port"
$ready = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Milliseconds 350
    try {
        $resp = Invoke-RestMethod -Uri "$Url/api/health" -TimeoutSec 2
        if ($resp.status -eq "ok") { $ready = $true; break }
    } catch {}
}

if (-not $ready) {
    Write-Host "[QuantEvo] 服务未能就绪，请检查日志：$LogErr" -ForegroundColor Red
    exit 1
}

Write-Host "[QuantEvo] 客户端已就绪：$Url (PID=$($proc.Id))" -ForegroundColor Green
Write-Host "[QuantEvo] 停止服务请运行：.\start-quantevo.ps1 -Stop" -ForegroundColor DarkGray
if (-not $NoBrowser) {
    Start-Process $Url
}
