@echo off
if not exist "%~dp0work\studio-install\character.json" (
    echo Run Install Glimmer.cmd first. If Workshop is already installed, use its original folder.
    pause
    exit /b 1
)
call "%~dp0outputs\Glimmer-Studio\Start Glimmer.cmd"
