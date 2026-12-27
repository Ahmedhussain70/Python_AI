@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
set "PY_SCRIPT=%SCRIPT_DIR%extend.py"

if exist "%LOCALAPPDATA%\Programs\Python\Python314\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python314\python.exe" "%PY_SCRIPT%" %*
    exit /b %ERRORLEVEL%
)

where python >nul 2>nul
if %ERRORLEVEL%==0 (
    python --version >nul 2>nul
    if %ERRORLEVEL%==0 (
        python "%PY_SCRIPT%" %*
        exit /b %ERRORLEVEL%
    )
)

where py >nul 2>nul
if %ERRORLEVEL%==0 (
    py -3 "%PY_SCRIPT%" %*
    exit /b %ERRORLEVEL%
)

echo Error: Working Python 3 interpreter not found.
exit /b 1
