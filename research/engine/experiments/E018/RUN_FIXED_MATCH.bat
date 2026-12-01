@echo off
setlocal
cd /d "%~dp0..\..\..\.." || exit /b 1
echo Starting fixed-node tournament with live plain-text progress...
python -u "%~dp0run_fixed_match.py"
if errorlevel 1 (
  echo Match stopped. Upload diagnostic ZIP.
  pause
  exit /b 1
)
echo Upload E018 match ZIP.
pause
exit /b 0
