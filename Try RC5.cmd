@echo off
setlocal
set "studio=%USERPROFILE%\.unsloth\studio\unsloth_studio\Scripts\python.exe"
if not exist "%studio%" (
    echo Unsloth Studio was not found for this Windows account.
    pause
    exit /b 1
)
"%studio%" -I -B -u "%~dp0tests\learning_trial.py"
if errorlevel 1 goto failed
echo.
echo Optional live comparison. Run from the updated installation with a local model loaded.
echo T compares changing rules in 12 runs. F runs all 26 hard tasks 6 times each.
echo Allow several hours for the full comparison.
echo The model can run real programs with your account permissions.
echo Use a disposable Windows account. Temporary project copies do not sandbox programs.
echo See docs\RC5.md for details and smaller trials.
choice /C NTF /N /M "N to finish, T for changing rules, F for all hard tasks [N/T/F] "
if errorlevel 4 goto failed
if errorlevel 3 (
    "%studio%" -I -B -u "%~dp0tests\paired_hard.py" --live
    if errorlevel 1 goto failed
    pause
) else if errorlevel 2 (
    "%studio%" -I -B -u "%~dp0tests\paired_hard.py" --live --transfer
    if errorlevel 1 goto failed
    pause
)
exit /b 0
:failed
echo Trial incomplete. Check the message above.
pause
exit /b 1
