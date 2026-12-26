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
echo Tests 26 hard tasks in pairs over three rounds. Allow several hours.
echo The model can run real programs with your account permissions.
echo Use a disposable Windows account. Temporary project copies do not sandbox programs.
echo See docs\RC5.md for details and smaller trials.
choice /C NY /N /M "Run the live benchmark now? [N/Y] "
if errorlevel 3 goto failed
if errorlevel 2 (
    "%studio%" -I -B -u "%~dp0tests\paired_hard.py" --live
    if errorlevel 1 goto failed
    pause
)
exit /b 0
:failed
echo Trial incomplete. Check the message above.
pause
exit /b 1
