# Python Environment Setup Script for Fintech Demo Monorepo
# This script manages Python virtual environments and dependencies

param(
    [Parameter(Position=0)]
    [ValidateSet("setup", "install", "install-dev", "install-apis", "install-consumers", "clean", "freeze", "help")]
    [string]$Action = "help",
    
    [Parameter()]
    [string]$Service = $null,
    
    [Parameter()]
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$VenvPath = "venv"
$RootPath = Split-Path -Parent $PSScriptRoot

function Write-Status {
    param([string]$Message, [string]$Color = "Green")
    Write-Host "🐍 $Message" -ForegroundColor $Color
}

function Write-Error {
    param([string]$Message)
    Write-Host "❌ $Message" -ForegroundColor Red
}

function Test-PythonInstalled {
    try {
        $pythonVersion = python --version 2>&1
        if ($LASTEXITCODE -eq 0) {
            Write-Status "Found Python: $pythonVersion"
            return $true
        }
    }
    catch {
        Write-Error "Python not found. Please install Python 3.8+ and add it to PATH"
        return $false
    }
    return $false
}

function Setup-VirtualEnvironment {
    Write-Status "Setting up Python virtual environment..."
    
    if (Test-Path $VenvPath) {
        if ($Force) {
            Write-Status "Removing existing virtual environment..." "Yellow"
            Remove-Item -Recurse -Force $VenvPath
        } else {
            Write-Status "Virtual environment already exists. Use -Force to recreate." "Yellow"
            return
        }
    }
    
    python -m venv $VenvPath
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to create virtual environment"
        exit 1
    }
    
    Write-Status "Virtual environment created successfully"
    Write-Status "Activate with: .\venv\Scripts\Activate.ps1" "Cyan"
}

function Activate-VirtualEnvironment {
    if (-not (Test-Path "$VenvPath\Scripts\Activate.ps1")) {
        Write-Error "Virtual environment not found. Run 'setup-python.ps1 setup' first."
        exit 1
    }
    
    & "$VenvPath\Scripts\Activate.ps1"
}

function Install-Dependencies {
    param([string]$RequirementsFile)
    
    Write-Status "Installing dependencies from $RequirementsFile..."
    
    if (-not (Test-Path $RequirementsFile)) {
        Write-Error "Requirements file not found: $RequirementsFile"
        exit 1
    }
    
    python -m pip install --upgrade pip
    python -m pip install -r $RequirementsFile
    
    if ($LASTEXITCODE -eq 0) {
        Write-Status "Dependencies installed successfully"
    } else {
        Write-Error "Failed to install dependencies"
        exit 1
    }
}

function Install-ServiceDependencies {
    param([string]$ServicePath)
    
    $serviceReq = Join-Path $ServicePath "requirements.txt"
    if (Test-Path $serviceReq) {
        Write-Status "Installing dependencies for service: $ServicePath"
        Install-Dependencies $serviceReq
    }
}

function Freeze-Dependencies {
    Write-Status "Generating requirements-frozen.txt with pinned versions..."
    python -m pip freeze > "requirements-frozen.txt"
    Write-Status "Frozen requirements saved to requirements-frozen.txt"
}

function Clean-Environment {
    Write-Status "Cleaning Python environment..." "Yellow"
    
    if (Test-Path $VenvPath) {
        Remove-Item -Recurse -Force $VenvPath
        Write-Status "Virtual environment removed"
    }
    
    if (Test-Path "requirements-frozen.txt") {
        Remove-Item "requirements-frozen.txt"
        Write-Status "Frozen requirements file removed"
    }
    
    # Clean __pycache__ directories
    Get-ChildItem -Recurse -Directory -Name "__pycache__" | ForEach-Object {
        Remove-Item -Recurse -Force $_
    }
    
    # Clean .pyc files
    Get-ChildItem -Recurse -File -Filter "*.pyc" | Remove-Item -Force
    
    Write-Status "Python cache files cleaned"
}

function Show-Help {
    Write-Host @"
🐍 Python Environment Manager for Fintech Demo Monorepo

USAGE:
    .\scripts\setup-python.ps1 <action> [options]

ACTIONS:
    setup           Create virtual environment
    install         Install base dependencies (requirements.txt)
    install-dev     Install development dependencies
    install-apis    Install API-specific dependencies
    install-consumers Install consumer-specific dependencies
    clean           Remove virtual environment and cache files
    freeze          Generate requirements-frozen.txt with current versions
    help            Show this help message

OPTIONS:
    -Service <name>  Target specific service (e.g., accounts-api, risk-engine)
    -Force          Force recreate virtual environment

EXAMPLES:
    # Initial setup
    .\scripts\setup-python.ps1 setup
    .\scripts\setup-python.ps1 install

    # Development setup
    .\scripts\setup-python.ps1 install-dev

    # Install for API development
    .\scripts\setup-python.ps1 install-apis

    # Install for consumer development  
    .\scripts\setup-python.ps1 install-consumers

    # Clean everything
    .\scripts\setup-python.ps1 clean -Force

VIRTUAL ENVIRONMENT:
    After setup, activate with: .\venv\Scripts\Activate.ps1
    Deactivate with: deactivate

"@ -ForegroundColor Cyan
}

# Main execution
Set-Location $RootPath

switch ($Action.ToLower()) {
    "setup" {
        if (-not (Test-PythonInstalled)) { exit 1 }
        Setup-VirtualEnvironment
    }
    
    "install" {
        Install-Dependencies "requirements.txt"
    }
    
    "install-dev" {
        Install-Dependencies "requirements.txt"
        Install-Dependencies "requirements-dev.txt"
    }
    
    "install-apis" {
        Install-Dependencies "requirements-apis.txt"
    }
    
    "install-consumers" {
        Install-Dependencies "requirements-consumers.txt"
    }
    
    "clean" {
        Clean-Environment
    }
    
    "freeze" {
        Freeze-Dependencies
    }
    
    "help" {
        Show-Help
    }
    
    default {
        Show-Help
        exit 1
    }
}

Write-Status "Operation completed successfully! ✨"