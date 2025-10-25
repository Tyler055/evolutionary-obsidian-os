# Health check script for ObsidianOS (Windows PowerShell)
# Usage: .\health_check.ps1 [-Comprehensive] [-Component <name>] [-Timeout <seconds>]

param(
    [switch]$Comprehensive,
    [string]$Component = "",
    [int]$Timeout = 30,
    [string]$InstallDir = "C:\obsidian-os"
)

# Set error action preference
$ErrorActionPreference = "Continue"

# Colors for output
function Write-Log {
    param([string]$Message, [string]$Color = "White")
    $timestamp = Get-Date -Format "HH:mm:ss"
    Write-Host "[$timestamp] $Message" -ForegroundColor $Color
}

function Write-Success {
    param([string]$Message)
    Write-Host "[✓] $Message" -ForegroundColor Green
}

function Write-Warning {
    param([string]$Message)
    Write-Host "[⚠] $Message" -ForegroundColor Yellow
}

function Write-Error {
    param([string]$Message)
    Write-Host "[✗] $Message" -ForegroundColor Red
}

function Test-ServiceStatus {
    Write-Log "Checking service status..." -Color Blue
    
    Set-Location $InstallDir
    
    try {
        $containers = & docker-compose ps --format json | ConvertFrom-Json
        $allRunning = $true
        
        foreach ($container in $containers) {
            if ($container.State -eq "running") {
                Write-Success "Container $($container.Service) is running"
            } else {
                Write-Error "Container $($container.Service) is not running (State: $($container.State))"
                $allRunning = $false
            }
        }
        
        return $allRunning
    }
    catch {
        Write-Error "Failed to check service status: $($_.Exception.Message)"
        return $false
    }
}

function Test-SystemResources {
    Write-Log "Checking system resources..." -Color Blue
    
    # Check memory usage
    $memory = Get-WmiObject -Class Win32_OperatingSystem
    $totalMemory = $memory.TotalVisibleMemorySize / 1MB
    $freeMemory = $memory.FreePhysicalMemory / 1MB
    $memoryUsage = [math]::Round((($totalMemory - $freeMemory) / $totalMemory) * 100, 1)
    
    if ($memoryUsage -gt 90) {
        Write-Warning "High memory usage: $memoryUsage%"
    } else {
        Write-Success "Memory usage: $memoryUsage%"
    }
    
    # Check disk usage
    $drive = Get-WmiObject -Class Win32_LogicalDisk -Filter "DeviceID='C:'"
    $diskUsage = [math]::Round((($drive.Size - $drive.FreeSpace) / $drive.Size) * 100, 1)
    
    if ($diskUsage -gt 90) {
        Write-Warning "High disk usage: $diskUsage%"
    } else {
        Write-Success "Disk usage: $diskUsage%"
    }
    
    # Check CPU usage (average over 5 seconds)
    $cpuUsage = (Get-Counter "\Processor(_Total)\% Processor Time" -SampleInterval 1 -MaxSamples 5 | 
                 Select-Object -ExpandProperty CounterSamples | 
                 Measure-Object -Property CookedValue -Average).Average
    $cpuUsage = [math]::Round($cpuUsage, 1)
    
    if ($cpuUsage -gt 80) {
        Write-Warning "High CPU usage: $cpuUsage%"
    } else {
        Write-Success "CPU usage: $cpuUsage%"
    }
}

function Test-NetworkConnectivity {
    Write-Log "Checking network connectivity..." -Color Blue
    
    # Check if ports are listening
    $ports = @(8080, 8443, 9090, 3000)
    foreach ($port in $ports) {
        $connection = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
        if ($connection) {
            Write-Success "Port $port is listening"
        } else {
            Write-Warning "Port $port is not listening"
        }
    }
    
    # Check HTTP endpoints
    $endpoints = @(
        @{ Url = "http://localhost:8080/health"; Name = "Persona interface" },
        @{ Url = "http://localhost:8443/health"; Name = "Admin interface" },
        @{ Url = "http://localhost:9090/-/healthy"; Name = "Prometheus" },
        @{ Url = "http://localhost:3000/api/health"; Name = "Grafana" }
    )
    
    foreach ($endpoint in $endpoints) {
        try {
            $response = Invoke-WebRequest -Uri $endpoint.Url -TimeoutSec 5 -UseBasicParsing
            if ($response.StatusCode -eq 200) {
                Write-Success "$($endpoint.Name) is responding"
            } else {
                Write-Warning "$($endpoint.Name) returned status code: $($response.StatusCode)"
            }
        }
        catch {
            Write-Error "$($endpoint.Name) is not responding"
        }
    }
}

function Test-DatabaseConnectivity {
    Write-Log "Checking database connectivity..." -Color Blue
    
    Set-Location $InstallDir
    
    try {
        $result = & docker-compose exec -T postgres psql -U obsidian -d obsidian_os -c "SELECT 1;" 2>$null
        if ($LASTEXITCODE -eq 0) {
            Write-Success "Database connection successful"
            return $true
        } else {
            Write-Error "Database connection failed"
            return $false
        }
    }
    catch {
        Write-Error "Database connection test failed: $($_.Exception.Message)"
        return $false
    }
}

function Test-AIComponents {
    Write-Log "Checking AI components..." -Color Blue
    
    Set-Location $InstallDir
    
    if ($Component) {
        # Check specific component
        try {
            $result = & docker-compose exec -T obsidian-core python -m obsidian_os.utils.component_health --component $Component --timeout $Timeout 2>$null
            if ($LASTEXITCODE -eq 0) {
                Write-Success "Component $Component is healthy"
                return $true
            } else {
                Write-Error "Component $Component is unhealthy"
                return $false
            }
        }
        catch {
            Write-Error "Failed to check component $Component : $($_.Exception.Message)"
            return $false
        }
    } else {
        # Check all components
        $components = @("super_ai_alpha", "super_ai_omega", "bridger", "sentinel", "interpreter", "architect", "warden", "chronicler", "umbra")
        $allHealthy = $true
        
        foreach ($comp in $components) {
            try {
                $result = & docker-compose exec -T obsidian-core python -m obsidian_os.utils.component_health --component $comp --timeout 10 2>$null
                if ($LASTEXITCODE -eq 0) {
                    Write-Success "Component $comp is healthy"
                } else {
                    Write-Warning "Component $comp is unhealthy"
                    $allHealthy = $false
                }
            }
            catch {
                Write-Warning "Failed to check component $comp"
                $allHealthy = $false
            }
        }
        
        return $allHealthy
    }
}

function Test-ConsensusStatus {
    Write-Log "Checking consensus status..." -Color Blue
    
    Set-Location $InstallDir
    
    try {
        $result = & docker-compose exec -T obsidian-core python -m obsidian_os.security.consensus_status --timeout $Timeout 2>$null
        if ($LASTEXITCODE -eq 0) {
            Write-Success "Consensus is healthy"
            return $true
        } else {
            Write-Error "Consensus issues detected"
            return $false
        }
    }
    catch {
        Write-Error "Consensus check failed: $($_.Exception.Message)"
        return $false
    }
}

function Test-PerformanceMetrics {
    Write-Log "Checking performance metrics..." -Color Blue
    
    Set-Location $InstallDir
    
    try {
        # Check response times
        $responseTime = & docker-compose exec -T obsidian-core python -m obsidian_os.monitoring.get_metric --metric response_time_p95 2>$null
        if ($LASTEXITCODE -eq 0 -and $responseTime) {
            $responseTimeValue = [double]$responseTime
            if ($responseTimeValue -gt 1000) {
                Write-Warning "High response time: $responseTime ms"
            } else {
                Write-Success "Response time: $responseTime ms"
            }
        }
        
        # Check error rate
        $errorRate = & docker-compose exec -T obsidian-core python -m obsidian_os.monitoring.get_metric --metric error_rate 2>$null
        if ($LASTEXITCODE -eq 0 -and $errorRate) {
            $errorRateValue = [double]$errorRate
            if ($errorRateValue -gt 0.01) {
                Write-Warning "High error rate: $errorRate%"
            } else {
                Write-Success "Error rate: $errorRate%"
            }
        }
    }
    catch {
        Write-Warning "Performance metrics check failed: $($_.Exception.Message)"
    }
}

function Test-SecurityStatus {
    Write-Log "Checking security status..." -Color Blue
    
    Set-Location $InstallDir
    
    try {
        # Check for tainted components
        $taintedCount = & docker-compose exec -T obsidian-core python -m obsidian_os.security.taint_status --count-only 2>$null
        if ($LASTEXITCODE -eq 0) {
            $taintedCountValue = [int]$taintedCount
            if ($taintedCountValue -gt 0) {
                Write-Error "$taintedCount tainted components detected"
                return $false
            } else {
                Write-Success "No tainted components detected"
            }
        }
        
        # Check integrity
        $integrityResult = & docker-compose exec -T obsidian-core python -m obsidian_os.security.integrity_check --quick 2>$null
        if ($LASTEXITCODE -eq 0) {
            Write-Success "System integrity verified"
            return $true
        } else {
            Write-Error "System integrity check failed"
            return $false
        }
    }
    catch {
        Write-Error "Security check failed: $($_.Exception.Message)"
        return $false
    }
}

# Main health check function
function Start-HealthCheck {
    Write-Host "=== ObsidianOS Health Check ===" -ForegroundColor Cyan
    Write-Host "Timestamp: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor White
    Write-Host "Comprehensive: $Comprehensive" -ForegroundColor White
    Write-Host "Component: $(if ($Component) { $Component } else { 'all' })" -ForegroundColor White
    Write-Host "Timeout: $Timeout seconds" -ForegroundColor White
    Write-Host ""
    
    $exitCode = 0
    
    # Basic checks
    if (-not (Test-ServiceStatus)) { $exitCode = 1 }
    Test-SystemResources
    Test-NetworkConnectivity
    if (-not (Test-DatabaseConnectivity)) { $exitCode = 1 }
    
    # AI system checks (if comprehensive)
    if ($Comprehensive) {
        if (-not (Test-AIComponents)) { $exitCode = 1 }
        if (-not (Test-ConsensusStatus)) { $exitCode = 1 }
        Test-PerformanceMetrics
        if (-not (Test-SecurityStatus)) { $exitCode = 1 }
    }
    
    Write-Host ""
    if ($exitCode -eq 0) {
        Write-Success "=== Health Check PASSED ==="
    } else {
        Write-Error "=== Health Check FAILED ==="
    }
    
    exit $exitCode
}

# Run health check
Start-HealthCheck