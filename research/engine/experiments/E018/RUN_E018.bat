@echo off
setlocal
cd /d "%~dp0..\..\..\.." || goto failed
python "%~dp0run_e018.py" %*
if errorlevel 1 goto failed
echo Upload the E018 ZIP named above.
pause
exit /b 0
:failed
echo E018 stopped. Upload any diagnostic ZIP printed above.
pause
exit /b 1
