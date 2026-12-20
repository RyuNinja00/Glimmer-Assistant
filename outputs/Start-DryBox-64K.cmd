@echo off
setlocal
if "%~1"=="" goto usage
if not exist "%~1\verify.cjs" goto usage
if not exist "%~dp0diagnostics.cjs" exit /b 2
set "HOOK=%~dp0diagnostics.cjs"
set NODE_OPTIONS=%NODE_OPTIONS% --require="%HOOK:\=/%"
call "%~dp0Start-Glimmer-64K.cmd" "%~1" medium
exit /b %ERRORLEVEL%
:usage
echo Drag a trusted DryBox working copy containing verify.cjs onto this file.
exit /b 1
