@echo off
setlocal
set "studio=%USERPROFILE%\.unsloth\studio\unsloth_studio\Scripts\python.exe"
if not exist "%studio%" (
    echo Unsloth Studio was not found for this Windows account.
    pause
    exit /b 1
)
echo Update an existing Glimmer folder from this download. Open Unsloth Studio first.
"%studio%" -I -B -u "%~dp0work\source_update.py" %*
pause
