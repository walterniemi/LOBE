@echo off
setlocal
cd /d "%~dp0..\..\..\.." || exit /b 1
echo SANI sidecar - offline research only
echo 1 - Synthetic tests
echo 2 - N010 offline tactical leaf planner
echo 3 - E050 opportunity preview (no searches)
echo Q - Exit
choice /c 123Q /n /m "Choose: "
if errorlevel 4 exit /b 0
if errorlevel 3 goto opportunity
if errorlevel 2 goto leaves
py -3 -m unittest discover -s "%~dp0" -p test_sidecar.py
goto done
:leaves
set /p "ZIP=Path to completed N003 ZIP: "
set /p "OUT=New output folder: "
if not defined ZIP exit /b 1
if not defined OUT exit /b 1
py -3 -u "%~dp0n010.py" --archive "%ZIP:"=%" --out "%OUT:"=%"
goto done
:opportunity
set /p "ZIP=Path to completed N003 ZIP: "
if not defined ZIP exit /b 1
py -3 -u "%~dp0e050.py" --archive "%ZIP:"=%" --out "research/engine/results/sani-e050"
:done
set RC=%ERRORLEVEL%
pause
exit /b %RC%
