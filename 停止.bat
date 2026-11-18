@echo off
setlocal
cd /d "%~dp0"
echo Stopping SwiftCanvas (ports 7871 / 8191)...
powershell -NoProfile -Command "$ids=@(); foreach($p in 7871,8191){$ids += (Get-NetTCPConnection -LocalPort $p -ErrorAction SilentlyContinue | Where-Object {$_.State -eq 'Listen'}).OwningProcess}; $ids=$ids|Where-Object{$_}|Sort-Object -Unique; if($ids){$ids|ForEach-Object{Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue}; Start-Sleep -Seconds 2; Write-Output 'Stopped.'}else{Write-Output 'No process listening on 7871/8191.'}"
echo Done.
pause
