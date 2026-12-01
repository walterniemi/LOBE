@echo off
setlocal
cd /d "%~dp0..\..\..\.." || exit /b 1
echo N003 - Teacher calibration, no training
echo 1 - Freeze inputs and preview (no engine searches)
echo 2 - Run one new root (resume)
echo 3 - Run up to four new roots (resume)
echo Q - Return
choice /c 123Q /n /m "Select: "
if errorlevel 4 exit /b 0
if errorlevel 3 goto batch
if errorlevel 2 goto single
set MODE=--plan-only
goto run
:batch
set MODE=--batch 4
goto run
:single
set MODE=--batch 1
:run
python -u "%~dp0run_n003.py" %MODE%
set RC=%ERRORLEVEL%
pause
exit /b %RC%
