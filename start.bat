@echo off
chcp 65001 >nul
set PYTHONUTF8=1
title CodeClass
cd /d "%~dp0"
py -3 -c "import sys" >nul 2>&1
if %errorlevel%==0 (
  py -3 launcher.py
  goto end
)
python -c "import sys" >nul 2>&1
if %errorlevel%==0 (
  python launcher.py
  goto end
)
echo Python is not installed. See README.txt
start "" notepad "%~dp0README.txt"
:end
echo.
pause
