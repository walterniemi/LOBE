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
rem Prefer the same Python launcher used by N002, but check dependencies first.
where py >nul 2>nul
if errorlevel 1 goto plain
py -3 -c "import sys,chess,numpy; assert sys.version_info >= (3,10)" >nul 2>nul
if errorlevel 1 goto plain
py -3 -u "%~dp0run_n003.py" %MODE%
goto done
:plain
python -c "import sys,chess,numpy; assert sys.version_info >= (3,10)" >nul 2>nul
if errorlevel 1 goto missing
python -u "%~dp0run_n003.py" %MODE%
goto done
:missing
echo No Python 3.10+ interpreter with python-chess and numpy found.
echo Use the Python environment that completed N002. No packages installed automatically.
pause
exit /b 1
:done
set RC=%ERRORLEVEL%
pause
exit /b %RC%
