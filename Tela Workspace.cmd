@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
title Tela Workspace
python -B ui\server.py
if errorlevel 1 pause
