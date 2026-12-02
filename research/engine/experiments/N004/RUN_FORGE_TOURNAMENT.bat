@echo off
cd /d "%~dp0\..\..\..\.."
py -3 -u research/engine/experiments/N004/run_forge_tournament.py --run %*
if errorlevel 1 echo Forge stopped with an error. Review the log before retrying.
pause
