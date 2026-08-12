#Requires -Version 5.1
<#
.SYNOPSIS
  egis-knowledge Windows 一键初始化脚本

.DESCRIPTION
  1. Docker 启动 Milvus + PostgreSQL
  2. 等待 Milvus 就绪
  3. 安装 pymilvus 并创建 Milvus collection
  4. 验证初始化结果

.PARAMETER Rebuild
  删除重建 Milvus collection（危险！会丢失已有数据）

.EXAMPLE
  .\init-windows.ps1
  .\init-windows.ps1 -Rebuild

.NOTES
  前置条件:
  - Docker Desktop 已安装并运行
  - Python 3.12+ 已安装并在 PATH 中
#>
param(
    [switch]$Rebuild
)

$ErrorActionPreference = "Stop"

$ScriptDir  = Split-Path -Parent $MyInvocation.MyCommand.Path
$ComposeFile = Join-Path $ScriptDir "docker\docker-compose.yml"

function Write-Step([string]$msg) {
    Write-Host "`n[*] $msg" -ForegroundColor Cyan
}
function Write-Ok([string]$msg) {
    Write-Host "    [OK] $msg" -ForegroundColor Green
}
function Write-Err([string]$msg) {
    Write-Host "    [ERROR] $msg" -ForegroundColor Red
}

# ── 1. 检查 Docker ──
Write-Step "检查 Docker Desktop..."
docker info >$null 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Err "Docker Desktop 未运行, 请先启动 Docker Desktop"
    exit 1
}
Write-Ok "Docker 正在运行"

# ── 2. 启动容器 ──
Write-Step "启动 Milvus + PostgreSQL 容器..."
docker compose -f "$ComposeFile" up -d
if ($LASTEXITCODE -ne 0) {
    Write-Err "容器启动失败"
    exit 1
}
Write-Ok "容器已启动"

# ── 3. 等待 Milvus 就绪 ──
Write-Step "等待 Milvus 就绪 (最多约 120 秒)..."
$milvusReady = $false
for ($i = 0; $i -lt 40; $i++) {
    Start-Sleep -Seconds 3
    try {
        $resp = Invoke-WebRequest -Uri "http://localhost:9091/healthz" -UseBasicParsing -TimeoutSec 3
        if ($resp.StatusCode -eq 200) {
            $milvusReady = $true
            break
        }
    } catch {
        Write-Host "    等待中... ($($i + 1)/40)"
    }
}
if (-not $milvusReady) {
    Write-Err "Milvus 在 120 秒内未就绪"
    Write-Host "    排查: docker compose -f `"$ComposeFile`" logs milvus"
    exit 1
}
Write-Ok "Milvus 已就绪"

# ── 4. 检查 Python + 安装 pymilvus ──
Write-Step "检查 Python 环境..."
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    $pythonCmd = Get-Command python3 -ErrorAction SilentlyContinue
}
if (-not $pythonCmd) {
    Write-Err "未找到 Python, 请先安装 Python 3.12+"
    exit 1
}
$python = $pythonCmd.Source
Write-Ok "Python: $python"

Write-Step "安装/升级 pymilvus..."
& $python -m pip install --upgrade pymilvus
if ($LASTEXITCODE -ne 0) {
    Write-Err "pymilvus 安装失败"
    exit 1
}
Write-Ok "pymilvus 已就绪"

# ── 5. 创建 Milvus collection ──
$initScript = Join-Path $ScriptDir "scripts\init_milvus_collections.py"
if ($Rebuild) {
    Write-Step "删除重建 Milvus collection (--drop)..."
    & $python $initScript --drop
} else {
    Write-Step "创建 Milvus collection..."
    & $python $initScript
}
if ($LASTEXITCODE -ne 0) {
    Write-Err "collection 初始化失败"
    exit 1
}
Write-Ok "Milvus collection 初始化完成"

# ── 6. 验证 PostgreSQL 表结构 ──
Write-Step "验证 PostgreSQL 表结构..."
$pgCheck = "SELECT table_name FROM information_schema.tables WHERE table_name LIKE 'ek_%' ORDER BY table_name;"
docker compose -f "$ComposeFile" exec -T postgres psql -U weknora -d weknora -c $pgCheck
Write-Ok "PostgreSQL 初始化完成"

# ── 7. 完成 ──
Write-Step "初始化完成!"
Write-Host ""
Write-Host "服务地址:" -ForegroundColor White
Write-Host "  Milvus gRPC:   localhost:19530"
Write-Host "  Milvus 健康检查: http://localhost:9091/healthz"
Write-Host "  MinIO 控制台:  http://localhost:9001 (minioadmin/minioadmin)"
Write-Host "  PostgreSQL:   localhost:5432 (weknora/weknora123)"
Write-Host ""
Write-Host "后续操作:" -ForegroundColor White
Write-Host "  启动服务:  uv run egis-knowledge"
Write-Host "  停止容器:  docker compose -f docker\docker-compose.yml down"
Write-Host "  清空数据:  docker compose -f docker\docker-compose.yml down -v"
Write-Host ""
