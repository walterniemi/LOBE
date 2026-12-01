@echo off
setlocal
cd /d "%~dp0..\.." || goto failed
:menu
echo.
echo LOBE RESEARCH LABORATORY
echo 1 - Magnitude: 40 games at 10+0.1
echo 2 - Referee: complete all recorded moves and reference searches (parallel)
echo 3 - E025: automated desktop browser suite
echo 4 - E025: randomized pilot order
echo 5 - Magnitude: 60+0.6 follow-up (explicit opt-in)
echo Q - Exit
choice /c 12345Q /n /m "Select experiment: "
if errorlevel 6 exit /b 0
if errorlevel 5 goto long
if errorlevel 4 goto random
if errorlevel 3 goto browser
if errorlevel 2 goto referee
if errorlevel 1 goto magnitude
goto menu
:magnitude
call "%~dp0experiments\E020\RUN_MAGNITUDE.bat"
goto menu
:referee
call "%~dp0forensics\RUN_REFEREE.bat"
goto menu
:browser
call "%~dp0experiments\E025\browser\RUN_E025.bat"
goto menu
:random
call "%~dp0experiments\E025\browser\RUN_E025.bat" --random
goto menu
:long
call "%~dp0experiments\E020\RUN_MAGNITUDE.bat" --60
goto menu
:failed
echo Could not enter repository root.
pause
exit /b 1
