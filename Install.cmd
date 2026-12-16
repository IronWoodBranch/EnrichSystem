@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
if not exist "scripts\install_windows.py" goto unzip
if not exist "Start.cmd" goto unzip
echo LifeAgent - Windows 11 setup. Run as a normal user.
echo Git, Node.js LTS, uv, Docker Desktop and Ollama will be checked.
echo Docker Desktop may request administrator approval or a restart.
echo This installer does not restart Windows or change execution policy.
set "PATH=%PATH%;%ProgramFiles%\Git\cmd;%LOCALAPPDATA%\Programs\Git\cmd;%ProgramFiles%\nodejs;%LOCALAPPDATA%\Microsoft\WinGet\Links;%USERPROFILE%\.local\bin;%ProgramFiles%\Docker\Docker\resources\bin;%LOCALAPPDATA%\Programs\DockerDesktop\resources\bin;%LOCALAPPDATA%\Programs\Ollama"
call :ensure git.exe Git.Git
if errorlevel 1 goto failed
node.exe -e "const [m,n]=process.versions.node.split('.').map(Number);process.exit(Number(!(m>22 || (m===22 && n>=12))))" 2>nul
if not errorlevel 1 goto nodeok
call :install OpenJS.NodeJS.LTS
if errorlevel 1 goto failed
:nodeok
where npm.cmd >nul 2>&1
if errorlevel 1 goto failed
call :ensure uv.exe astral-sh.uv
if errorlevel 1 goto failed
call :ensure ollama.exe Ollama.Ollama
if errorlevel 1 goto failed
call :ensure docker.exe Docker.DockerDesktop
if errorlevel 1 goto failed
set "PYTHONUTF8=1"
set "DOCKER_CONTEXT=default"
set "OLLAMA_HOST=127.0.0.1:11434"
set "OLLAMA_NO_CLOUD=1"
uv.exe run --no-project --no-config --python 3.12 -- python -I scripts\install_windows.py
if errorlevel 1 goto failed
call Start.cmd
exit /b %errorlevel%

:ensure
where %1 >nul 2>&1
if not errorlevel 1 exit /b 0
call :install %2
if errorlevel 1 exit /b 1
where %1 >nul 2>&1
exit /b %errorlevel%

:install
where winget.exe >nul 2>&1
if errorlevel 1 (
    echo Install or update App Installer from Microsoft Store for WinGet support.
    exit /b 1
)
echo Installing %1 from WinGet...
winget.exe install --id %1 --exact --source winget
exit /b %errorlevel%

:unzip
echo Extract the entire GitHub ZIP first, then double click Install.cmd.
pause
exit /b 1

:failed
echo Setup stopped. Check the message above. If Windows requests a restart,
echo save your work, restart manually, then rerun Install.cmd in the same folder.
pause
exit /b 1
