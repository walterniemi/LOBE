@echo off
setlocal
cd /d "%~dp0..\..\..\.." || goto failed
python "%~dp0run_magnitude.py" %*
if errorlevel 1 goto failed
echo.
echo Finished. Upload the ZIP archive named above.
pause
exit /b 0
:failed
echo.
echo Run stopped. Upload any ZIP archive printed above.
pause
exit /b 1
