@echo off
setlocal
set "studio=%USERPROFILE%\.unsloth\studio\unsloth_studio\Scripts\python.exe"
echo Glimmer Workshop setup
echo.
if not exist "%~dp0work\install.py" (
    echo Extract the entire ZIP first. Open the extracted folder and try again.
    goto failed
)
if not exist "%studio%" (
    echo Install Unsloth Desktop for Windows and open it to set up Unsloth Studio.
    echo https://unsloth.ai/docs/get-started/install/windows-installation
    echo Wait for setup to finish, load a local model, then run this file again.
    goto failed
)
"%studio%" -I -B -u "%~dp0work\install.py" %*
if errorlevel 1 goto failed
pause
exit /b 0

:failed
echo.
echo Setup stopped. See docs\SETUP.md for help.
pause
exit /b 1
