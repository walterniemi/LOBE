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
echo 6 - E018: build and screen new root-search candidate
echo 7 - E018: grade every native decision with depth-30 referee
echo 8 - E018: frozen algorithm on 24 new holdout positions
echo 9 - E018: new memory, adaptive depth and history-free control
echo T - E018: fixed-node competition (8-game pilot, then resume batches)
echo P - Magnitude-P: 100 fixed-node games vs frozen Magnitude
echo S - Magnitude family: 40 games each vs Stockfish19
echo I - E048: Magnitude intensity (40 games each vs Stockfish19)
echo N - N002: smallnet learning and recovery laboratory
echo L - N003: teacher-label calibration laboratory
echo Q - Exit
choice /c 123456789TPSINLQ /n /m "Select experiment: "
if errorlevel 16 exit /b 0
if errorlevel 15 goto n003
if errorlevel 14 goto n002
if errorlevel 13 goto e048
if errorlevel 12 goto e047sf
if errorlevel 11 goto e047
if errorlevel 10 goto e018match
if errorlevel 9 goto e018family
if errorlevel 8 goto e018holdout
if errorlevel 7 goto e018ref
if errorlevel 6 goto e018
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
:e018
call "%~dp0experiments\E018\RUN_E018.bat"
goto menu
:e018ref
call "%~dp0forensics\RUN_REFEREE.bat" --native
goto menu
:e018holdout
call "%~dp0experiments\E018\RUN_E018.bat" --holdout
goto menu
:e018family
call "%~dp0experiments\E018\RUN_FAMILY.bat"
goto menu
:e018match
call "%~dp0experiments\E018\RUN_FIXED_MATCH.bat"
goto menu
:e047
python -u "%~dp0experiments\E047\run_promotion.py"
pause
goto menu
:e047sf
python -u "%~dp0experiments\E047\run_promotion.py" --stockfish
pause
goto menu
:e048
python -u "%~dp0experiments\E047\run_promotion.py" --intensity
pause
goto menu
:n002
call "%~dp0experiments\N002\RUN_N002.bat"
goto menu
:n003
call "%~dp0experiments\N003\RUN_N003.bat"
goto menu
:failed
echo Could not enter repository root.
pause
exit /b 1
