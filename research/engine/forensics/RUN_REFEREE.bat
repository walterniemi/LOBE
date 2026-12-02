@echo off
setlocal
cd /d "%~dp0..\..\.." || goto failed
python "%~dp0run_referee.py" %*
if errorlevel 1 goto failed
echo.
echo Upload the referee ZIP named above. Run again only if coverage remains incomplete.
pause
exit /b 0
:failed
echo Referee stopped. Upload the diagnostic ZIP if generated.
pause
exit /b 1
