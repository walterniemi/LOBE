@echo off
setlocal
cd /d "%~dp0..\..\..\.." || exit /b 1
echo N002 - Neural evaluation research (native, no deployment)
echo 1 - Prepare and check network parity only
echo 2 - Screen and grade up to four new roots (resume)
echo 3 - Finish all remaining roots and train original value/rank pair
echo 4 - Train optional regularized quantization-aware pair (completed study required)
echo Q - Return
choice /c 1234Q /n /m "Choose: "
if errorlevel 5 exit /b 0
if errorlevel 4 goto guarded
if errorlevel 3 goto all
if errorlevel 2 goto batch
set MODE=--prepare
goto run
:batch
set MODE=--batch
goto run
:all
set MODE=--all
goto run
:guarded
set MODE=--guarded
:run
where py >nul 2>nul
if errorlevel 1 goto plain
py -3 -u "%~dp0run_n002.py" %MODE%
goto done
:plain
python -u "%~dp0run_n002.py" %MODE%
:done
set RC=%ERRORLEVEL%
if not "%RC%"=="0" echo N002 stopped. See console and diagnostic ZIP if created.
pause
exit /b %RC%
