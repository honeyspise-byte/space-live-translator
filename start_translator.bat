@echo off
chcp 65001 >nul
cd /d "%~dp0"

netstat -ano | findstr ":8765 " | findstr "LISTENING" >nul
if %errorlevel% neq 0 (
    echo スペース同時通訳リスナーを起動しています...
    start "スペース同時通訳リスナー" python -X utf8 server.py
    timeout /t 2 /nobreak >nul
)

start "" "http://127.0.0.1:8765"
