@echo off
setlocal
set "PYTHONUTF8=1"
set "NODE_OPTIONS="
set "LABPY=%USERPROFILE%\.unsloth\studio\unsloth_studio\Scripts\pythonw.exe"
if not exist "%LABPY%" goto missing
if not exist "%~dp0Glimmer-Lab\desk.py" goto missing
start "" "%LABPY%" -X utf8 "%~dp0Glimmer-Lab\desk.py"
exit /b 0
:missing
echo Keep this launcher beside the Glimmer-Lab folder on the Unsloth workstation.
pause
exit /b 1
