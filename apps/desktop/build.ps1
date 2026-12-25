# Builds dist\QuantEvo (portable folder), a portable zip and a per-user installer.
#   powershell -ExecutionPolicy Bypass -File apps\desktop\build.ps1 [-SkipWeb] [-SkipInstaller]
# Needs: Node >= 22.19, Python 3.12, internet for the first run. .NET Framework 4.8 compiler ships with Windows.
param([switch]$SkipWeb, [switch]$SkipInstaller, [string]$Version = "1.0.0")
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$desk = $PSScriptRoot
$repo = Split-Path -Parent (Split-Path -Parent $desk)
$cache = Join-Path $repo ".build"
$dist = Join-Path $repo "dist"
$app = Join-Path $dist "QuantEvo"

function Invoke-Native([scriptblock]$Command, [string]$What, [int]$Ok = 0) {
    $ErrorActionPreference = "Continue"
    & $Command 2>&1 | Out-Host
    if ($LASTEXITCODE -gt $Ok) { throw "$What failed with exit code $LASTEXITCODE" }
}
function Get-Package($Name, $Ver, $Folder) {
    if (-not (Test-Path $Folder)) {
        New-Item -ItemType Directory -Force $cache | Out-Null
        Invoke-WebRequest "https://www.nuget.org/api/v2/package/$Name/$Ver" -OutFile "$cache\$Name.zip" -UseBasicParsing
        Expand-Archive "$cache\$Name.zip" $Folder -Force
    }
}

Write-Host "==> Python runtime"
$py = "$cache\python"
if (-not (Test-Path "$py\python.exe")) {
    New-Item -ItemType Directory -Force $py | Out-Null
    Invoke-WebRequest https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip -OutFile "$cache\py-embed.zip" -UseBasicParsing
    Expand-Archive "$cache\py-embed.zip" $py -Force
}
if (-not (Test-Path "$py\Lib\site-packages\fastapi")) {
    Invoke-Native { python -m pip install --quiet --only-binary=:all: --target "$py\Lib\site-packages" -r "$desk\requirements.txt" } "pip install"
}
Set-Content "$py\python312._pth" "python312.zip`n.`nLib\site-packages`n..\..`nimport site" -Encoding ascii

if (-not $SkipWeb) {
    Write-Host "==> Web build"
    Push-Location "$desk\web"
    if (-not (Test-Path node_modules\next)) { Invoke-Native { npm ci --no-audit --no-fund } "npm ci" }
    $env:NODE_OPTIONS = "--max-old-space-size=3072"
    $env:NEXT_TELEMETRY_DISABLED = "1"
    Invoke-Native { npm run build } "next build"
    $env:NODE_OPTIONS = ""
    Pop-Location
}

Write-Host "==> Stage"
Invoke-Native { python "$desk\stage.py" (Get-Command node).Source } "stage"
Push-Location "$app\web"
Invoke-Native { npm ci --omit=dev --no-audit --no-fund } "npm ci (production)"
Pop-Location

Write-Host "==> Launcher"
$wv = "$cache\webview2"
Get-Package "Microsoft.Web.WebView2" "1.0.2903.40" $wv
Copy-Item "$wv\lib\net462\Microsoft.Web.WebView2.Core.dll", "$wv\lib\net462\Microsoft.Web.WebView2.WinForms.dll", "$wv\runtimes\win-x64\native\WebView2Loader.dll" $app
$csc = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
Invoke-Native {
    & $csc /nologo /target:winexe /platform:x64 /optimize+ "/out:$app\QuantEvo.exe" "/win32icon:$desk\launcher\quantevo.ico" `
        "/win32manifest:$desk\launcher\app.manifest" /r:System.Windows.Forms.dll /r:System.Drawing.dll `
        "/r:$app\Microsoft.Web.WebView2.Core.dll" "/r:$app\Microsoft.Web.WebView2.WinForms.dll" "$desk\launcher\Program.cs"
} "csc"

Write-Host "==> Portable zip"
$zip = "$dist\QuantEvo-$Version-win-x64-portable.zip"
if (Test-Path $zip) { Remove-Item $zip -Force }
Invoke-Native { & "$env:WINDIR\System32\tar.exe" -a -c -f $zip -C $dist QuantEvo } "zip"

if (-not $SkipInstaller) {
    Write-Host "==> Installer"
    $inno = "$cache\inno"
    Get-Package "Tools.InnoSetup" "6.4.3" $inno
    Invoke-Native { & "$inno\tools\ISCC.exe" /Q "/DVersion=$Version" "/DSource=$app" "/DOut=$dist" "$desk\installer.iss" } "ISCC"
}
Get-ChildItem $dist -File | Select-Object FullName, @{ n = "MB"; e = { [math]::Round($_.Length / 1MB, 1) } }
