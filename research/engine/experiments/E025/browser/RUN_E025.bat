@echo off
setlocal
cd /d "%~dp0..\..\..\..\.." || goto failed
where node >nul 2>&1 || goto missing
node "%~dp0auto-run.mjs" %*
if errorlevel 1 goto failed
echo.
echo Finished. Upload the JSONL archive named above.
pause
exit /b 0
:missing
echo Node.js 22 or later is required.
:failed
echo.
echo Run stopped. If an archive was created, upload it for diagnosis.
pause
exit /b 1
