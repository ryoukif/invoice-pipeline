@echo off
setlocal EnableExtensions

set "ROOT_DIR=%~dp0"
cd /d "%ROOT_DIR%"

call :find_python
if errorlevel 1 goto :missing_python

call :check_python_version
if errorlevel 1 goto :unsupported_python

call :require_tool latexmk
if errorlevel 1 goto :missing_latex

call :require_tool xelatex
if errorlevel 1 goto :missing_latex

echo Checking Python package dependencies...
%PYTHON_CMD% -c "import PyQt6, jinja2, pydantic" >nul 2>nul
if errorlevel 1 (
    echo Missing Python dependencies detected.
    call :install_python_dependencies
    if errorlevel 1 goto :dependency_install_failed
)

echo Starting Invoice Pipeline...
%PYTHON_CMD% -m app.main
set "APP_EXIT=%ERRORLEVEL%"
if not "%APP_EXIT%"=="0" (
    echo.
    echo Invoice Pipeline exited with code %APP_EXIT%.
    pause
    exit /b %APP_EXIT%
)

exit /b 0

:find_python
where py >nul 2>nul
if not errorlevel 1 (
    set "PYTHON_CMD=py -3"
    exit /b 0
)

where python >nul 2>nul
if not errorlevel 1 (
    set "PYTHON_CMD=python"
    exit /b 0
)

exit /b 1

:check_python_version
%PYTHON_CMD% -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)" >nul 2>nul
exit /b %ERRORLEVEL%

:require_tool
where %~1 >nul 2>nul
exit /b %ERRORLEVEL%

:install_python_dependencies
%PYTHON_CMD% -m pip --version >nul 2>nul
if errorlevel 1 (
    echo pip is not available for the selected Python interpreter.
    echo Trying to bootstrap pip with ensurepip...
    %PYTHON_CMD% -m ensurepip --upgrade
    if errorlevel 1 exit /b 1
)

echo Installing project dependencies with pip...
%PYTHON_CMD% -m pip install -e "%ROOT_DIR%"
if errorlevel 1 exit /b 1

%PYTHON_CMD% -c "import PyQt6, jinja2, pydantic" >nul 2>nul
exit /b %ERRORLEVEL%

:missing_python
echo.
echo Python 3.12 or newer was not found.
echo Install Python from https://www.python.org/downloads/windows/ and enable PATH.
pause
exit /b 1

:unsupported_python
echo.
echo Python was found, but Invoice Pipeline requires Python 3.12 or newer.
echo Update Python and try again.
pause
exit /b 1

:missing_latex
echo.
echo A required LaTeX tool was not found.
echo Install a TeX distribution such as MiKTeX or TeX Live and make sure
echo both latexmk and xelatex are available on PATH.
pause
exit /b 1

:dependency_install_failed
echo.
echo Python dependencies could not be installed with pip.
echo Check the output above, then run this command manually if needed:
echo %PYTHON_CMD% -m pip install -e "%ROOT_DIR%"
pause
exit /b 1
