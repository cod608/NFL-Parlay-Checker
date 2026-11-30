@echo off
cd /d "%~dp0"

:: /k keeps the server window open so you can see any errors or exact URL
start "NFL_PREDI Server" cmd /k py nfl_nba_predi.py

echo Waiting for NFL_PREDI server to boot on port 7860...
:wait_loop
powershell -Command "try { $t = New-Object Net.Sockets.TcpClient('127.0.0.1', 7860); $t.Close(); exit 0 } catch { exit 1 }" >nul 2>&1
if %errorlevel% neq 0 (
    timeout /t 1 /nobreak >nul
    goto wait_loop
)

start msedge --app=http://127.0.0.1:7860