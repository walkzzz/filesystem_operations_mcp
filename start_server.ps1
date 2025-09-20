# PowerShell script to start the Windows File Operations MCP Server

param(
    [string]$LogLevel = "INFO",
    [string]$Host = "localhost",
    [int]$Port = 8000,
    [string]$ConfigFile = "",
    [switch]$ListTools,
    [switch]$ValidateConfig,
    [switch]$Version,
    [switch]$Help
)

Write-Host "Windows File Operations MCP Server" -ForegroundColor Green
Write-Host "=====================================" -ForegroundColor Green
Write-Host ""

# Check if Python is available
try {
    $pythonVersion = python --version 2>&1
    Write-Host "Python version: $pythonVersion" -ForegroundColor Cyan
} catch {
    Write-Host "Error: Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python 3.8 or later" -ForegroundColor Yellow
    exit 1
}

# Build command arguments
$args = @()

if ($LogLevel) {
    $args += "--log-level", $LogLevel
}

if ($Host -ne "localhost") {
    $args += "--host", $Host
}

if ($Port -ne 8000) {
    $args += "--port", $Port
}

if ($ConfigFile) {
    if (Test-Path $ConfigFile) {
        $args += "--config-file", $ConfigFile
    } else {
        Write-Host "Error: Configuration file not found: $ConfigFile" -ForegroundColor Red
        exit 1
    }
}

if ($ListTools) {
    $args += "--list-tools"
}

if ($ValidateConfig) {
    $args += "--validate-config"
}

if ($Version) {
    $args += "--version"
}

if ($Help) {
    $args += "--help"
}

# Start the server
Write-Host "Starting server with arguments: $args" -ForegroundColor Cyan
Write-Host ""

try {
    python start_server.py @args
} catch {
    Write-Host "Error starting server: $_" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Server stopped." -ForegroundColor Yellow