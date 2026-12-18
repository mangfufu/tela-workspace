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
python -X utf8 -B ui\launch.py %*
goto result
:launcher
py -3 -X utf8 -B ui\launch.py %*
:result
set "rc=%errorlevel%"
:finish
popd
if not "%rc%"=="0" if /i not "%~1"=="--quiet" pause
exit /b %rc%
