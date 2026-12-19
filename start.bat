@echo off
setlocal
chcp 65001 >nul
title Tela Workspace
pushd "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "PYTHONPATH="
python -c "import sys;sys.exit(sys.version_info[:2] < (3,10))" >nul 2>&1
if not errorlevel 1 goto python
py -3 -c "import sys;sys.exit(sys.version_info[:2] < (3,10))" >nul 2>&1
if not errorlevel 1 goto launcher
echo Python 3.10+ is required. Install it from https://www.python.org/downloads/windows/
echo 请先安装 Python 3.10 或更高版本，安装时勾选 Add Python to PATH。
set "rc=1"
goto finish
:python
set "runner=python"
goto prepare
:launcher
set "runner=py -3"
:prepare
%runner% -X utf8 -B ui\launch.py --prepare %*
set "rc=%errorlevel%"
if "%rc%"=="11" goto private
if not "%rc%"=="10" goto finish
goto serve
:private
set "runner=runtime\python\Scripts\python.exe"
:serve
if not defined TELA_HOME if not exist "bin\tela.exe" set "TELA_HOME=%CD%\runtime\tela"
%runner% -X utf8 -B ui\server.py %*
:result
set "rc=%errorlevel%"
:finish
popd
if not "%rc%"=="0" if /i not "%~1"=="--quiet" pause
exit /b %rc%
