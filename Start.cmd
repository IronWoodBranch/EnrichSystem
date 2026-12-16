@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
set "PATH=%LOCALAPPDATA%\Microsoft\WinGet\Links;%USERPROFILE%\.local\bin;%PATH%"
where uv.exe >nul 2>&1
if not errorlevel 1 goto ready
where winget.exe >nul 2>&1
if errorlevel 1 goto missing
choice /C YN /M "Install uv for this user via winget?"
if not "%errorlevel%"=="1" goto missing
winget.exe install --id astral-sh.uv --exact --source winget --scope user
where uv.exe >nul 2>&1
if errorlevel 1 goto missing
:ready
set "PYTHONUTF8=1"
uv.exe sync --locked
if errorlevel 1 goto failed
uv.exe run --locked python scripts/start.py %*
if errorlevel 1 goto failed
exit /b 0
:missing
echo Install uv and reopen Start.cmd. https://docs.astral.sh/uv/
:failed
echo Check the error above and README.md.
pause
exit /b 1
