@echo off
setlocal
python "%~dp0Prepare-DryBox.py" "%~1"
if errorlevel 1 goto fail
echo Copy prepared. Use the printed folder with Start-DryBox-64K.cmd, then Check-DryBox.cmd.
if "%~2"=="" pause
exit /b 0
:fail
if "%~2"=="" pause
exit /b 2
