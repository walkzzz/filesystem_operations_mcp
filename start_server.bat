@echo off
REM Windows batch file to start the MCP server

echo Starting Windows File Operations MCP Server...
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.8 or later
    pause
    exit /b 1
)

REM Start the server
python start_server.py %*

REM Pause if there was an error
if errorlevel 1 (
    echo.
    echo Server exited with error code %errorlevel%
    pause
)