@echo off
setlocal
cd /d "%~dp0..\..\..\.." || exit /b 1
python "%~dp0run_family.py"
if errorlevel 1 (
  echo Family screen stopped; upload diagnostic ZIP.
  pause
  exit /b 1
)
echo Upload E018 family ZIP.
pause
exit /b 0
