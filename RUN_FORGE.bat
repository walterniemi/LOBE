@echo off
setlocal
cd /d "%~dp0" || exit /b 1
py -3 -u "research\engine\experiments\N004\run_forge_tournament.py" --run --workers 6 --resume-scheduler-upgrade --resume-stop %*
exit /b %errorlevel%
