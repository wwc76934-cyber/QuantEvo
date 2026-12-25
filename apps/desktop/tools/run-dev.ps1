# Starts the app headless against a throwaway home and writes the launch URL to <AppHome>\url.txt.
param([Parameter(Mandatory)][string]$AppHome, [string]$Root, [string]$Node = "node")
if (-not $Root) { $Root = Split-Path -Parent $PSScriptRoot }
$env:QUANTEVO_HOME = $AppHome
New-Item -ItemType Directory -Force $AppHome | Out-Null
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = $Node
$psi.Arguments = "`"$Root\start.mjs`""
$psi.UseShellExecute = $false
$psi.RedirectStandardInput = $true
$psi.RedirectStandardOutput = $true
$psi.StandardOutputEncoding = [System.Text.Encoding]::UTF8
$psi.CreateNoWindow = $true
$p = [System.Diagnostics.Process]::Start($psi)
while ($null -ne ($line = $p.StandardOutput.ReadLine())) {
  if ($line -match '^QUANTEVO_') { Set-Content "$AppHome\url.txt" $line -Encoding utf8; break }
}
# Stay alive (holding stdin open) until <AppHome>\stop appears.
while (-not $p.HasExited -and -not (Test-Path "$AppHome\stop")) { Start-Sleep -Milliseconds 700 }
if (-not $p.HasExited) { $p.StandardInput.Close(); $p.WaitForExit(8000) | Out-Null }
