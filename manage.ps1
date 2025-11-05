# FinTech Demo Management Script (PowerShell)
# Usage: .\manage.ps1 [command] [options]

param(
    [Parameter(Position=0)]
    [string]$Command,
    [Parameter(Position=1)]
    [string]$Service = ""
)

$ProjectName = "fintech-demo"

# Helper functions
function Write-Info {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Blue
}

function Write-Success {
    param([string]$Message)
    Write-Host "[SUCCESS] $Message" -ForegroundColor Green
}

function Write-Warning {
    param([string]$Message)
    Write-Host "[WARNING] $Message" -ForegroundColor Yellow
}

function Write-Error {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

# Check if Docker is running
function Test-Docker {
    try {
        docker info | Out-Null
        return $true
    } catch {
        Write-Error "Docker is not running. Please start Docker first."
        return $false
    }
}

# Build all services
function Build-Services {
    Write-Info "Building all services..."
    docker-compose -p $ProjectName build
    if ($LASTEXITCODE -eq 0) {
        Write-Success "All services built successfully!"
    } else {
        Write-Error "Build failed!"
        exit 1
    }
}

# Start core API services only
function Start-APIs {
    Write-Info "Starting core API services..."
    docker-compose -p $ProjectName up -d accounts-api transactions-api payments-api cards-api loans-api
    if ($LASTEXITCODE -eq 0) {
        Write-Success "Core API services started!"
    } else {
        Write-Error "Failed to start services!"
        exit 1
    }
}

# Start all services including consumers
function Start-All {
    Write-Info "Starting all services..."
    docker-compose -p $ProjectName --profile consumers up -d
    if ($LASTEXITCODE -eq 0) {
        Write-Success "All services started!"
    } else {
        Write-Error "Failed to start services!"
        exit 1
    }
}

# Start services in development mode
function Start-Dev {
    Write-Info "Starting services in development mode..."
    docker-compose -f docker-compose.yml -f docker-compose.dev.yml -p $ProjectName up -d
    if ($LASTEXITCODE -eq 0) {
        Write-Success "Development environment started!"
    } else {
        Write-Error "Failed to start development environment!"
        exit 1
    }
}

# Start services in production mode
function Start-Prod {
    Write-Info "Starting services in production mode..."
    docker-compose -f docker-compose.yml -f docker-compose.prod.yml -p $ProjectName up -d
    if ($LASTEXITCODE -eq 0) {
        Write-Success "Production environment started!"
    } else {
        Write-Error "Failed to start production environment!"
        exit 1
    }
}

# Stop all services
function Stop-Services {
    Write-Info "Stopping all services..."
    docker-compose -p $ProjectName down
    if ($LASTEXITCODE -eq 0) {
        Write-Success "All services stopped!"
    } else {
        Write-Error "Failed to stop services!"
        exit 1
    }
}

# Check health of all services
function Test-Health {
    Write-Info "Checking service health..."
    
    $services = @(
        @{ Name = "accounts-api"; Port = 7400 },
        @{ Name = "transactions-api"; Port = 7401 },
        @{ Name = "payments-api"; Port = 7402 },
        @{ Name = "cards-api"; Port = 7403 },
        @{ Name = "loans-api"; Port = 7404 }
    )
    
    foreach ($service in $services) {
        try {
            $response = Invoke-WebRequest -Uri "http://localhost:$($service.Port)/health" -TimeoutSec 5 -UseBasicParsing
            if ($response.StatusCode -eq 200) {
                Write-Success "$($service.Name) is healthy"
            } else {
                Write-Error "$($service.Name) returned status $($response.StatusCode)"
            }
        } catch {
            Write-Error "$($service.Name) is not responding"
        }
    }
}

# Show logs for all or specific service
function Show-Logs {
    param([string]$ServiceName)
    
    if ([string]::IsNullOrEmpty($ServiceName)) {
        Write-Info "Showing logs for all services..."
        docker-compose -p $ProjectName logs -f
    } else {
        Write-Info "Showing logs for $ServiceName..."
        docker-compose -p $ProjectName logs -f $ServiceName
    }
}

# Clean up everything
function Remove-All {
    $confirmation = Read-Host "This will remove all containers, networks, and volumes. Are you sure? (y/N)"
    if ($confirmation -eq 'y' -or $confirmation -eq 'Y') {
        Write-Info "Cleaning up..."
        docker-compose -p $ProjectName down -v --remove-orphans
        docker system prune -f
        Write-Success "Cleanup completed!"
    } else {
        Write-Info "Cleanup cancelled."
    }
}

# Show service status
function Show-Status {
    Write-Info "Service Status:"
    docker-compose -p $ProjectName ps
}

# Main script logic
if (-not (Test-Docker)) {
    exit 1
}

switch ($Command) {
    "build" {
        Build-Services
    }
    "start-apis" {
        Start-APIs
    }
    "start-all" {
        Start-All
    }
    "dev" {
        Start-Dev
    }
    "prod" {
        Start-Prod
    }
    "stop" {
        Stop-Services
    }
    "health" {
        Test-Health
    }
    "logs" {
        Show-Logs $Service
    }
    "status" {
        Show-Status
    }
    "cleanup" {
        Remove-All
    }
    "restart" {
        Stop-Services
        Start-Sleep -Seconds 2
        Start-APIs
    }
    default {
        Write-Host "FinTech Demo Management Script (PowerShell)" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "Usage: .\manage.ps1 [command]" -ForegroundColor White
        Write-Host ""
        Write-Host "Commands:" -ForegroundColor White
        Write-Host "  build        Build all service images" -ForegroundColor Gray
        Write-Host "  start-apis   Start core API services only" -ForegroundColor Gray
        Write-Host "  start-all    Start all services including consumers" -ForegroundColor Gray
        Write-Host "  dev          Start in development mode with hot reload" -ForegroundColor Gray
        Write-Host "  prod         Start in production mode" -ForegroundColor Gray
        Write-Host "  stop         Stop all services" -ForegroundColor Gray
        Write-Host "  restart      Restart core API services" -ForegroundColor Gray
        Write-Host "  health       Check health of all services" -ForegroundColor Gray
        Write-Host "  logs [svc]   Show logs (optionally for specific service)" -ForegroundColor Gray
        Write-Host "  status       Show current service status" -ForegroundColor Gray
        Write-Host "  cleanup      Remove all containers, networks, and volumes" -ForegroundColor Gray
        Write-Host ""
        Write-Host "Examples:" -ForegroundColor White
        Write-Host "  .\manage.ps1 build" -ForegroundColor Gray
        Write-Host "  .\manage.ps1 start-apis" -ForegroundColor Gray
        Write-Host "  .\manage.ps1 dev" -ForegroundColor Gray
        Write-Host "  .\manage.ps1 logs accounts-api" -ForegroundColor Gray
        Write-Host "  .\manage.ps1 health" -ForegroundColor Gray
    }
}