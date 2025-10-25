# Automated deployment script for Evolutionary ObsidianOS (Windows PowerShell)
# Usage: .\deploy.ps1 -Environment [production|staging|development] [-Force] [-SkipBackup] [-DryRun]

param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("production", "staging", "development")]
    [string]$Environment,
    
    [switch]$Force,
    [switch]$SkipBackup,
    [switch]$DryRun,
    [string]$InstallDir = "C:\obsidian-os",
    [string]$BackupDir = "C:\obsidian-os\backups"
)

# Set error action preference
$ErrorActionPreference = "Stop"

# Colors for output
$Colors = @{
    Red = "Red"
    Green = "Green"
    Yellow = "Yellow"
    Blue = "Blue"
    Cyan = "Cyan"
}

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

function Test-Prerequisites {
    Write-Log "Checking prerequisites..." -Color Blue
    
    # Check Docker
    try {
        $dockerVersion = docker --version
        Write-Success "Docker found: $dockerVersion"
    }
    catch {
        Write-Error "Docker not found. Please install Docker Desktop for Windows."
        return $false
    }
    
    # Check Docker Compose
    try {
        $composeVersion = docker-compose --version
        Write-Success "Docker Compose found: $composeVersion"
    }
    catch {
        Write-Error "Docker Compose not found. Please install Docker Compose."
        return $false
    }
    
    # Check PowerShell version
    if ($PSVersionTable.PSVersion.Major -lt 5) {
        Write-Error "PowerShell 5.0 or higher required. Current version: $($PSVersionTable.PSVersion)"
        return $false
    }
    Write-Success "PowerShell version: $($PSVersionTable.PSVersion)"
    
    # Check available disk space (minimum 50GB)
    $drive = (Get-Item $InstallDir).PSDrive
    $freeSpace = (Get-WmiObject -Class Win32_LogicalDisk -Filter "DeviceID='$($drive.Name):'").FreeSpace / 1GB
    if ($freeSpace -lt 50) {
        Write-Error "Insufficient disk space. Required: 50GB, Available: $([math]::Round($freeSpace, 2))GB"
        return $false
    }
    Write-Success "Available disk space: $([math]::Round($freeSpace, 2))GB"
    
    # Check available memory (minimum 16GB)
    $totalMemory = (Get-WmiObject -Class Win32_ComputerSystem).TotalPhysicalMemory / 1GB
    if ($totalMemory -lt 16) {
        Write-Warning "Low system memory. Recommended: 16GB, Available: $([math]::Round($totalMemory, 2))GB"
    } else {
        Write-Success "System memory: $([math]::Round($totalMemory, 2))GB"
    }
    
    return $true
}

function Initialize-Environment {
    Write-Log "Initializing environment..." -Color Blue
    
    # Create installation directory
    if (-not (Test-Path $InstallDir)) {
        New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
        Write-Success "Created installation directory: $InstallDir"
    }
    
    # Create required subdirectories
    $subdirs = @("data", "logs", "backups", "models", "config\ssl", "tmp")
    foreach ($subdir in $subdirs) {
        $fullPath = Join-Path $InstallDir $subdir
        if (-not (Test-Path $fullPath)) {
            New-Item -ItemType Directory -Path $fullPath -Force | Out-Null
        }
    }
    Write-Success "Created directory structure"
    
    # Set up data directories for Docker volumes
    $dataDirs = @("postgres", "redis", "prometheus", "grafana", "alertmanager")
    foreach ($dataDir in $dataDirs) {
        $fullPath = Join-Path $InstallDir "data\$dataDir"
        if (-not (Test-Path $fullPath)) {
            New-Item -ItemType Directory -Path $fullPath -Force | Out-Null
        }
    }
    Write-Success "Created data directories"
}

function Copy-ConfigurationFiles {
    Write-Log "Copying configuration files..." -Color Blue
    
    # Copy environment-specific configuration
    $sourceConfig = "deployment\config_templates\$Environment.yml"
    $targetConfig = "config\$Environment.yml"
    
    if (Test-Path $sourceConfig) {
        Copy-Item $sourceConfig (Join-Path $InstallDir $targetConfig) -Force
        Write-Success "Copied $Environment configuration"
    } else {
        Write-Error "Configuration template not found: $sourceConfig"
        return $false
    }
    
    # Copy Docker Compose file
    $composeSource = "deployment\docker-compose.prod.yml"
    $composeTarget = Join-Path $InstallDir "docker-compose.yml"
    
    if (Test-Path $composeSource) {
        Copy-Item $composeSource $composeTarget -Force
        Write-Success "Copied Docker Compose configuration"
    } else {
        Write-Error "Docker Compose file not found: $composeSource"
        return $false
    }
    
    # Copy other configuration files
    $configFiles = @(
        "deployment\nginx.conf",
        "deployment\prometheus.yml",
        "deployment\alert_rules.yml"
    )
    
    foreach ($configFile in $configFiles) {
        if (Test-Path $configFile) {
            $fileName = Split-Path $configFile -Leaf
            Copy-Item $configFile (Join-Path $InstallDir "config\$fileName") -Force
        }
    }
    Write-Success "Copied additional configuration files"
    
    return $true
}

function Initialize-EnvironmentFile {
    Write-Log "Initializing environment file..." -Color Blue
    
    $envFile = Join-Path $InstallDir ".env"
    
    if (-not (Test-Path $envFile) -or $Force) {
        # Generate secure random passwords
        $dbPassword = -join ((1..32) | ForEach {[char]((65..90) + (97..122) + (48..57) | Get-Random)})
        $redisPassword = -join ((1..32) | ForEach {[char]((65..90) + (97..122) + (48..57) | Get-Random)})
        $secretKey = -join ((1..64) | ForEach {[char]((65..90) + (97..122) + (48..57) | Get-Random)})
        $jwtSecret = -join ((1..32) | ForEach {[char]((65..90) + (97..122) + (48..57) | Get-Random)})
        $grafanaPassword = -join ((1..16) | ForEach {[char]((65..90) + (97..122) + (48..57) | Get-Random)})
        
        $envContent = @"
# ObsidianOS Environment Configuration
# Generated on $(Get-Date -Format "yyyy-MM-dd HH:mm:ss")

# Database Configuration
DB_PASSWORD=$dbPassword

# Redis Configuration
REDIS_PASSWORD=$redisPassword

# Application Security
SECRET_KEY=$secretKey
JWT_SECRET=$jwtSecret

# Monitoring
GRAFANA_PASSWORD=$grafanaPassword

# Optional: External integrations (configure as needed)
# SLACK_WEBHOOK=https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK
# PAGERDUTY_KEY=your_pagerduty_integration_key_here

# Optional: Remote backup (configure as needed)
# REMOTE_BACKUP_URL=s3://your-backup-bucket/obsidian-os
# REMOTE_BACKUP_KEY=your_backup_encryption_key_here
"@
        
        Set-Content -Path $envFile -Value $envContent -Encoding UTF8
        
        # Set restrictive permissions (Windows equivalent)
        $acl = Get-Acl $envFile
        $acl.SetAccessRuleProtection($true, $false)
        $accessRule = New-Object System.Security.AccessControl.FileSystemAccessRule(
            [System.Security.Principal.WindowsIdentity]::GetCurrent().Name,
            "FullControl",
            "Allow"
        )
        $acl.SetAccessRule($accessRule)
        Set-Acl -Path $envFile -AclObject $acl
        
        Write-Success "Environment file created with secure passwords"
    } else {
        Write-Success "Environment file already exists"
    }
}

function Generate-SSLCertificates {
    Write-Log "Generating SSL certificates..." -Color Blue
    
    $sslDir = Join-Path $InstallDir "config\ssl"
    $certFile = Join-Path $sslDir "cert.pem"
    $keyFile = Join-Path $sslDir "key.pem"
    
    if (-not (Test-Path $certFile) -or $Force) {
        # Check if OpenSSL is available
        try {
            $opensslVersion = openssl version
            Write-Success "OpenSSL found: $opensslVersion"
            
            # Generate self-signed certificate
            $subject = "/C=US/ST=CA/L=San Francisco/O=ObsidianOS/CN=localhost"
            
            # Generate private key
            & openssl genrsa -out $keyFile 4096 2>$null
            
            # Generate certificate
            & openssl req -new -x509 -key $keyFile -out $certFile -days 365 -subj $subject 2>$null
            
            Write-Success "SSL certificates generated"
        }
        catch {
            Write-Warning "OpenSSL not found. Using PowerShell to generate certificates..."
            
            # Use PowerShell to generate self-signed certificate
            $cert = New-SelfSignedCertificate -DnsName "localhost" -CertStoreLocation "cert:\LocalMachine\My" -KeyLength 4096 -NotAfter (Get-Date).AddYears(1)
            
            # Export certificate and private key
            $certPassword = ConvertTo-SecureString -String "temp" -Force -AsPlainText
            Export-PfxCertificate -Cert $cert -FilePath (Join-Path $sslDir "temp.pfx") -Password $certPassword | Out-Null
            
            # Convert to PEM format (requires OpenSSL or manual conversion)
            Write-Warning "Manual certificate conversion may be required. Consider installing OpenSSL for automatic certificate generation."
        }
    } else {
        Write-Success "SSL certificates already exist"
    }
}

function Create-BackupBeforeDeployment {
    if ($SkipBackup) {
        Write-Log "Skipping backup (--SkipBackup specified)" -Color Yellow
        return $true
    }
    
    Write-Log "Creating backup before deployment..." -Color Blue
    
    # Check if system is already deployed
    $composeFile = Join-Path $InstallDir "docker-compose.yml"
    if (-not (Test-Path $composeFile)) {
        Write-Log "No existing deployment found, skipping backup" -Color Yellow
        return $true
    }
    
    # Create backup using existing script
    $backupScript = "deployment\scripts\backup.sh"
    if (Test-Path $backupScript) {
        try {
            # Run backup script in WSL or Git Bash if available
            if (Get-Command wsl -ErrorAction SilentlyContinue) {
                wsl bash -c "cd /mnt/c/obsidian-os && ./deployment/scripts/backup.sh --type config"
                Write-Success "Pre-deployment backup created"
            } else {
                Write-Warning "WSL not available. Manual backup recommended before deployment."
            }
        }
        catch {
            Write-Warning "Could not create automatic backup: $($_.Exception.Message)"
        }
    }
    
    return $true
}

function Pull-DockerImages {
    Write-Log "Pulling Docker images..." -Color Blue
    
    Set-Location $InstallDir
    
    try {
        & docker-compose pull
        Write-Success "Docker images pulled successfully"
        return $true
    }
    catch {
        Write-Error "Failed to pull Docker images: $($_.Exception.Message)"
        return $false
    }
}

function Start-Infrastructure {
    Write-Log "Starting infrastructure services..." -Color Blue
    
    Set-Location $InstallDir
    
    try {
        # Start database and cache first
        & docker-compose up -d postgres redis
        Write-Success "Database and cache services started"
        
        # Wait for services to be ready
        Write-Log "Waiting for services to initialize..." -Color Blue
        Start-Sleep -Seconds 30
        
        # Start monitoring services
        & docker-compose up -d prometheus grafana alertmanager
        Write-Success "Monitoring services started"
        
        return $true
    }
    catch {
        Write-Error "Failed to start infrastructure: $($_.Exception.Message)"
        return $false
    }
}

function Start-Application {
    Write-Log "Starting ObsidianOS application..." -Color Blue
    
    Set-Location $InstallDir
    
    try {
        # Start main application
        & docker-compose up -d obsidian-core
        Write-Success "ObsidianOS core started"
        
        # Start reverse proxy
        & docker-compose up -d nginx
        Write-Success "Reverse proxy started"
        
        return $true
    }
    catch {
        Write-Error "Failed to start application: $($_.Exception.Message)"
        return $false
    }
}

function Test-Deployment {
    Write-Log "Testing deployment..." -Color Blue
    
    # Wait for services to be fully ready
    Write-Log "Waiting for services to be ready..." -Color Blue
    Start-Sleep -Seconds 60
    
    # Test HTTP endpoints
    $endpoints = @(
        @{ Url = "http://localhost/health"; Name = "Health endpoint" },
        @{ Url = "http://localhost/api/v1/status"; Name = "Status endpoint" },
        @{ Url = "http://localhost:3000"; Name = "Grafana dashboard" },
        @{ Url = "http://localhost:9090"; Name = "Prometheus metrics" }
    )
    
    $allTestsPassed = $true
    
    foreach ($endpoint in $endpoints) {
        try {
            $response = Invoke-WebRequest -Uri $endpoint.Url -TimeoutSec 10 -UseBasicParsing
            if ($response.StatusCode -eq 200) {
                Write-Success "$($endpoint.Name) is responding"
            } else {
                Write-Warning "$($endpoint.Name) returned status code: $($response.StatusCode)"
                $allTestsPassed = $false
            }
        }
        catch {
            Write-Warning "$($endpoint.Name) is not responding: $($_.Exception.Message)"
            $allTestsPassed = $false
        }
    }
    
    # Check Docker container status
    Set-Location $InstallDir
    $containers = & docker-compose ps --format json | ConvertFrom-Json
    
    foreach ($container in $containers) {
        if ($container.State -eq "running") {
            Write-Success "Container $($container.Service) is running"
        } else {
            Write-Warning "Container $($container.Service) is not running (State: $($container.State))"
            $allTestsPassed = $false
        }
    }
    
    return $allTestsPassed
}

function Show-DeploymentSummary {
    param([bool]$Success)
    
    Write-Host ""
    Write-Host "=== Deployment Summary ===" -ForegroundColor Cyan
    Write-Host "Environment: $Environment" -ForegroundColor White
    Write-Host "Installation Directory: $InstallDir" -ForegroundColor White
    Write-Host "Timestamp: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor White
    
    if ($Success) {
        Write-Host ""
        Write-Success "=== Deployment Completed Successfully ==="
        Write-Host ""
        Write-Host "Access URLs:" -ForegroundColor Cyan
        Write-Host "  ObsidianOS API: http://localhost" -ForegroundColor White
        Write-Host "  Grafana Dashboard: http://localhost:3000 (admin / [check .env file])" -ForegroundColor White
        Write-Host "  Prometheus Metrics: http://localhost:9090" -ForegroundColor White
        Write-Host ""
        Write-Host "Next Steps:" -ForegroundColor Cyan
        Write-Host "  1. Review the deployment logs above" -ForegroundColor White
        Write-Host "  2. Access the Grafana dashboard to monitor system health" -ForegroundColor White
        Write-Host "  3. Run health checks: .\deployment\scripts\health_check.ps1" -ForegroundColor White
        Write-Host "  4. Review the operational runbooks in deployment\OPERATIONAL_RUNBOOKS.md" -ForegroundColor White
    } else {
        Write-Host ""
        Write-Error "=== Deployment Failed ==="
        Write-Host ""
        Write-Host "Troubleshooting:" -ForegroundColor Cyan
        Write-Host "  1. Check Docker logs: docker-compose logs" -ForegroundColor White
        Write-Host "  2. Verify system requirements are met" -ForegroundColor White
        Write-Host "  3. Check the troubleshooting guide: deployment\TROUBLESHOOTING_GUIDE.md" -ForegroundColor White
        Write-Host "  4. Review deployment logs above for specific errors" -ForegroundColor White
    }
    
    Write-Host ""
}

# Main deployment function
function Start-Deployment {
    Write-Host "=== ObsidianOS Automated Deployment ===" -ForegroundColor Cyan
    Write-Host "Environment: $Environment" -ForegroundColor White
    Write-Host "Installation Directory: $InstallDir" -ForegroundColor White
    Write-Host "Force: $Force" -ForegroundColor White
    Write-Host "Skip Backup: $SkipBackup" -ForegroundColor White
    Write-Host "Dry Run: $DryRun" -ForegroundColor White
    Write-Host "Timestamp: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor White
    Write-Host ""
    
    if ($DryRun) {
        Write-Log "DRY RUN MODE - No changes will be made" -Color Yellow
        Write-Host ""
    }
    
    # Check prerequisites
    if (-not (Test-Prerequisites)) {
        Show-DeploymentSummary -Success $false
        exit 1
    }
    
    if ($DryRun) {
        Write-Success "Dry run completed - all prerequisites met"
        return
    }
    
    # Confirm deployment in production
    if ($Environment -eq "production" -and -not $Force) {
        $confirmation = Read-Host "You are deploying to PRODUCTION. Are you sure? (yes/no)"
        if ($confirmation -ne "yes") {
            Write-Log "Deployment cancelled by user" -Color Yellow
            return
        }
    }
    
    try {
        # Initialize environment
        Initialize-Environment
        
        # Create backup before deployment
        if (-not (Create-BackupBeforeDeployment)) {
            throw "Backup creation failed"
        }
        
        # Copy configuration files
        if (-not (Copy-ConfigurationFiles)) {
            throw "Configuration setup failed"
        }
        
        # Initialize environment file
        Initialize-EnvironmentFile
        
        # Generate SSL certificates
        Generate-SSLCertificates
        
        # Pull Docker images
        if (-not (Pull-DockerImages)) {
            throw "Docker image pull failed"
        }
        
        # Start infrastructure services
        if (-not (Start-Infrastructure)) {
            throw "Infrastructure startup failed"
        }
        
        # Start application services
        if (-not (Start-Application)) {
            throw "Application startup failed"
        }
        
        # Test deployment
        $testsPassed = Test-Deployment
        
        # Show summary
        Show-DeploymentSummary -Success $testsPassed
        
        if (-not $testsPassed) {
            exit 1
        }
        
    }
    catch {
        Write-Error "Deployment failed: $($_.Exception.Message)"
        Show-DeploymentSummary -Success $false
        exit 1
    }
}

# Run deployment
Start-Deployment