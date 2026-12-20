@echo off
setlocal
set "NODE_OPTIONS="
node "%~dp0Check-DryBox.cjs" "%~1"
set "code=%ERRORLEVEL%"
if "%~2"=="" pause
exit /b %code%
