@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"

REM SwiftCanvas CPU-only launcher - for PCs WITHOUT an NVIDIA GPU.
REM Pure ASCII content to avoid Windows cmd encoding issues.

set "PY="
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not defined PY if exist "venv\Scripts\python.exe" set "PY=venv\Scripts\python.exe"
if not defined PY (
    where python >nul 2>&1 && set "PY=python"
)
if not defined PY (
    py -3 --version >nul 2>&1 && set "PY=py -3"
)
if not defined PY (
    echo [ERROR] Python not found. Install Python 3.10+ from https://www.python.org/
    pause
    exit /b 1
)

echo Using Python: %PY%
echo CPU-only mode - no NVIDIA GPU required. A 512x512 image may take 10-30 minutes.

echo Freeing ports 7871 / 8191 if held by a previous run...
powershell -NoProfile -Command "$ids=@(); foreach($p in 7871,8191){$ids += (Get-NetTCPConnection -LocalPort $p -ErrorAction SilentlyContinue | Where-Object {$_.State -eq 'Listen'}).OwningProcess}; $ids=$ids|Where-Object{$_}|Sort-Object -Unique; if($ids){$ids|ForEach-Object{Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue}; Start-Sleep -Seconds 2; Write-Output 'Ports freed.'}else{Write-Output 'Ports already free.'}"

echo.
echo Starting SwiftCanvas (CPU mode)... Open browser: http://127.0.0.1:7871
%PY% app.py --cpu %*
pause
