@echo off
setlocal
if "%~1"=="" goto usage
if not exist "%~1\." goto usage
set "EFFORT=medium"
if /I "%~2"=="high" set "EFFORT=high"
if /I "%~2"=="medium" set "EFFORT=medium"
if not "%~2"=="" if /I not "%~2"=="%EFFORT%" goto usage
set "UNSLOTH_CLI=%USERPROFILE%\.unsloth\studio\bin\unsloth.exe"
if not defined GLIMMER_MODEL exit /b 2
set "AGENT_BIN=%GLIMMER_AGENT_BIN%"
if not defined AGENT_BIN set "AGENT_BIN=%~dp0..\work\tools\node_modules\.bin"
if not exist "%UNSLOTH_CLI%" exit /b 2
if not exist "%AGENT_BIN%\opencode.cmd" exit /b 2
set "PATH=%AGENT_BIN%;%PATH%"
pushd "%~1" || exit /b 2
echo Workspace "%CD%"
echo Glimmer IQ3_XXS, 64K, %EFFORT% reasoning. Verify the selected model in OpenCode.
"%UNSLOTH_CLI%" start opencode --no-serve --model "%GLIMMER_MODEL%" --reasoning-effort %EFFORT% --max-seq-length 65536 --max-tokens 8128 --speculative-type auto
set "RUN_RESULT=%ERRORLEVEL%"
popd
exit /b %RUN_RESULT%
:usage
echo Usage: Start-Glimmer-64K.cmd "C:\path\to\working-copy" [medium or high]
exit /b 1

