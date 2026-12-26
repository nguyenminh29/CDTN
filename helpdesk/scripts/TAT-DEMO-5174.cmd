@echo off
setlocal
title IT Helpdesk - Tat demo 5174
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0demo-control.ps1" -Action stop -Port 5174
if errorlevel 1 (pause & exit /b 1)
timeout /t 3 >nul
