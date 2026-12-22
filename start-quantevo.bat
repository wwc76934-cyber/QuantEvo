@echo off
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-quantevo.ps1" %*
endlocal
