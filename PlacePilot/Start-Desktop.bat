@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  python start.py --desktop
) else (
  py -3 start.py --desktop
)
if errorlevel 1 pause
