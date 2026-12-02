@echo off
setlocal
cd /d "%~dp0" || exit /b 1
py -3 -u "research\engine\game_review\review_forge.py" --run --workers 6 --batch-seconds 240 --resume-dashboard-upgrade --resume-stop %*
exit /b %errorlevel%
