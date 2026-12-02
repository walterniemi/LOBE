@echo off
setlocal
cd /d "%~dp0..\..\.." || exit /b 1
if "%~1"=="" goto default
py -3 -u "%~dp0run_ota.py" %*
exit /b %errorlevel%
:default
py -3 -u "%~dp0run_ota.py" --archive "..\LOBE-Arena\ota-stage1-v1-20261202T205255977700Z.zip" --plan-only
exit /b %errorlevel%
