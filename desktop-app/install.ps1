#Requires -Version 5.1
<#
.SYNOPSIS
  安装「工程管理工作台」开源插件到本机，并可选配置共享知识库与桌面快捷方式。
.EXAMPLE
  .\install.ps1
  .\install.ps1 -InstallDir "D:\EngineeringWorkbench" -TemplateDir "D:\工程模板库" -SharedKbUrl "http://内网服务器:8790" -SharedKbToken "your-token"
#>
param(
  [string]$InstallDir = "$env:LOCALAPPDATA\EngineeringWorkbench",
  [string]$TemplateDir = "",
  [string]$Worklib = "",
  [string]$SharedKbUrl = "",
  [string]$SharedKbToken = "",
  [switch]$SkipDeps,
  [switch]$NoShortcut
)
$ErrorActionPreference = "Stop"
$src = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "== 工程管理工作台 安装器 ==" -ForegroundColor Cyan
Write-Host "源目录: $src"
Write-Host "安装目录: $InstallDir"

# 1) 检查 Python
$py = (Get-Command python -ErrorAction SilentlyContinue)
if (-not $py) {
  throw "未找到 Python。请先安装 Python 3.9+ 并勾选 Add python.exe to PATH，然后重新运行本脚本。"
}
$pyExe = $py.Source
Write-Host "Python: $pyExe"

# 2) 复制程序（不覆盖已有 config.json 和用户运行数据）
New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
$excludeDirs = @('.git', '__pycache__', 'node_modules', 'dist', 'release-v3', 'shared-kb-data')
$excludeFiles = @('config.json')
Get-ChildItem -LiteralPath $src -Force | ForEach-Object {
  if ($_.PSIsContainer) {
    if ($excludeDirs -contains $_.Name) { return }
    $dst = Join-Path $InstallDir $_.Name
    if (Test-Path -LiteralPath $dst) { Remove-Item -LiteralPath $dst -Recurse -Force }
    Copy-Item -LiteralPath $_.FullName -Destination $dst -Recurse -Force
  } else {
    if ($excludeFiles -contains $_.Name) { return }
    Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $InstallDir $_.Name) -Force
  }
}
Write-Host "程序文件已复制。"
# 不复制开发机上的运行态数据/测试配置，保证新安装是干净实例
foreach ($rel in @('data\knowledge-hub', 'data\doc-data', 'data\output', 'data\plan-ledger', 'data\state.json')) {
  $p = Join-Path $InstallDir $rel
  if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Recurse -Force -ErrorAction SilentlyContinue }
}
New-Item -ItemType Directory -Path (Join-Path $InstallDir 'data\knowledge-hub') -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $InstallDir 'data\doc-data') -Force | Out-Null

# 3) 安装 Python 依赖
if (-not $SkipDeps) {
  Write-Host "正在安装依赖（如已安装可加 -SkipDeps 跳过）..."
  & $pyExe -m pip install --disable-pip-version-check -q -r (Join-Path $InstallDir 'requirements.txt')
  if ($LASTEXITCODE -ne 0) { Write-Warning "部分依赖安装失败，可稍后手动执行：pip install -r requirements.txt" }
}

# 4) 生成前端页面（首次安装或缺少 web/index.html 时）
$webIndex = Join-Path $InstallDir 'web\index.html'
if (-not (Test-Path -LiteralPath $webIndex)) {
  Write-Host "正在生成网页桌面端页面..."
  & $pyExe -X utf8 (Join-Path $InstallDir 'build_desktop_html.py')
}

# 5) 写入配置并改写模板路径
$cfgArgs = @()
if ($TemplateDir) { $cfgArgs += @('--template-dir', $TemplateDir) }
if ($Worklib) { $cfgArgs += @('--worklib', $Worklib) }
if ($SharedKbUrl) { $cfgArgs += @('--shared-url', $SharedKbUrl) }
if ($SharedKbToken) { $cfgArgs += @('--shared-token', $SharedKbToken) }
$cfgScript = Join-Path $InstallDir 'configure_paths.py'
if ($cfgArgs.Count -gt 0 -or -not (Test-Path -LiteralPath (Join-Path $InstallDir 'config.json'))) {
  & $pyExe -X utf8 $cfgScript @cfgArgs
}

# 6) 创建桌面快捷方式
if (-not $NoShortcut) {
  try {
    $ws = New-Object -ComObject WScript.Shell
    $lnk = $ws.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) '工程管理工作台.lnk'))
    $lnk.TargetPath = Join-Path $InstallDir 'start.bat'
    $lnk.WorkingDirectory = $InstallDir
    $lnk.Description = '工程管理工作台（方案编制 / 审核 / 计划 / 资料 / 共享知识库）'
    $lnk.Save()
    Write-Host "已创建桌面快捷方式。"
  } catch { Write-Warning "创建快捷方式失败：$($_.Exception.Message)" }
}

Write-Host ""
Write-Host "安装完成！" -ForegroundColor Green
Write-Host "启动方式：双击桌面「工程管理工作台」，或运行 $InstallDir\start.bat"
Write-Host "访问地址：http://127.0.0.1:18766/"
Write-Host "共享知识库：默认从开源仓库公共镜像读取；团队共享可部署 shared-kb-server，再在知识库页配置服务地址和写入口令。"
