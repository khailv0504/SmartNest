@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
set "VENV_PY=.venv\Scripts\python.exe"

if exist "%VENV_PY%" goto dependencies
echo [1/3] Tao moi truong ao .venv ...
py -3.12 -c "import sys; assert sys.maxsize > 2**32" >nul 2>&1
if errorlevel 1 goto fallback
py -3.12 -m venv .venv
if errorlevel 1 goto failed
goto dependencies

:fallback
python -c "import sys; assert (3,11) <= sys.version_info[:2] <= (3,13) and sys.maxsize > 2**32" >nul 2>&1
if errorlevel 1 goto no_python
python -m venv .venv
if errorlevel 1 goto failed

:dependencies
echo [2/3] Kiem tra thu vien ...
"%VENV_PY%" -c "from PyQt5 import QtWidgets,uic; import numpy,requests" >nul 2>&1
if not errorlevel 1 goto demo
echo Can Internet cho lan cai dat dau tien.
"%VENV_PY%" -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto failed

:demo
echo [3/3] Khoi dong SmartNest ...
"%VENV_PY%" main.py %*
if errorlevel 1 goto failed
exit /b 0

:no_python
echo Can cai Python 3.12 x64 va Python Launcher. Xem README.md.
pause
exit /b 1

:failed
echo Loi khoi dong. Xem thong bao phia tren va muc Go loi trong README.md.
pause
exit /b 1
