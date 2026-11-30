@echo off
chcp 65001 >nul
title Logix GmbH - Neukunden-Pruefung Agent
cd /d "%~dp0"
echo.
echo   Logix GmbH - Neukunden-Pruefung Agent
echo   Web-App startet... Oeffne http://localhost:5000
echo.
start http://localhost:5000
"C:\Users\ES-SmartCargo\AppData\Local\Programs\Python\Python312\python.exe" app.py
pause
