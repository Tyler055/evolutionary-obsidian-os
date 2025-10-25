# Evolutionary ObsidianOS - Windows Installation Guide

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Deployment](#deployment)
5. [Post-Deployment Verification](#post-deployment-verification)
6. [Windows-Specific Considerations](#windows-specific-considerations)
7. [Troubleshooting](#troubleshooting)

## Prerequisites

### System Requirements

#### Minimum Hardware Requirements

- **CPU**: Intel Core i7 or AMD Ryzen 7 (8 cores minimum, 16 cores recommended)
- **RAM**: 32GB DDR4 (64GB recommended for optimal performance)
- **Storage**: 500GB NVMe SSD (1TB recommended)
- **GPU**: NVIDIA RTX 3080 or better (optional but recommended for AI workloads)
- **Network**: Gigabit Ethernet

#### Operating System

- **Windows 10 Pro/Enterprise** (version 2004 or later) or **Windows 11 Pro/Enterprise**
- **Windows Server 2019/2022** (for production deployments)
- **WSL 2** enabled (required for Linux containers)
- **Hyper-V** enabled (required for Docker Desktop)

#### Software Dependencies

- **Docker Desktop for Windows** 4.0+ with WSL 2 backend
- **PowerShell** 5.1+ (PowerShell 7+ recommended)
- **Git for Windows** (for cloning repository)
- **OpenSSL** (optional, for SSL certificate generation)

### Network Requirements

#### Ports

- **80/443**: HTTP/HTTPS (Nginx reverse proxy)
- **8080**: Persona interface (internal)
- **8443**: Admin interface (internal)
- **9090**: Prometheus metrics (internal)
- **3000**: Grafana dashboard (internal)

#### Windows Firewall Configuration

```powershell
# Allow HTTP/HTTPS traffic
New-NetFirewallRule -DisplayName "ObsidianOS HTTP" -Direction Inbound -Protocol TCP -LocalPort 80 -Action Allow
New-NetFirewallRule -DisplayName "ObsidianOS HTTPS" -Direction Inbound -Protocol TCP -LocalPort 443 -Action Allow

# Allow Docker Desktop ports (if needed for remote access)
New-NetFirewallRule -DisplayName "Docker Desktop" -Direction Inbound -Protocol TCP -LocalPort 2375,2376 -Action Allow
```

## Installation

### Step 1: Enable Required Windows Features

```powershell
# Run as Administrator
# Enable WSL 2
dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart
dism.exe /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart

# Enable Hyper-V (required for Docker Desktop)
Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V -All

# Restart required after enabling features
Restart-Computer
```

### Step 2: Install WSL 2

```powershell
# Install WSL 2
wsl --install

# Set WSL 2 as default version
wsl --set-default-version 2

# Install Ubuntu (recommended distribution)
wsl --install -d Ubuntu-22.04
```

### Step 3: Install Docker Desktop

1. Download Docker Desktop for Windows from [docker.com](https://www.docker.com/products/docker-desktop)
2. Run the installer with administrator privileges
3. During installation, ensure "Use WSL 2 instead of Hyper-V" is selected
4. Restart your computer when prompted
5. Start Docker Desktop and complete the initial setup

### Step 4: Install Git for Windows

1. Download Git for Windows from [git-scm.com](https://git-scm.com/download/win)
2. Run the installer with default settings
3. Verify installation:

```powershell
git --version
```

### Step 5: Install PowerShell 7 (Recommended)

```powershell
# Install via winget (Windows 10 1709+)
winget install Microsoft.PowerShell

# Or download from GitHub releases
# https://github.com/PowerShell/PowerShell/releases
```

### Step 6: Download ObsidianOS

```powershell
# Create installation directory
New-Item -ItemType Directory -Path "C:\obsidian-os" -Force
Set-Location "C:\obsidian-os"

# Clone repository
git clone https://github.com/your-org/evolutionary-obsidian-os.git .

# Or download and extract release package
# Invoke-WebRequest -Uri "https://releases.example.com/obsidian-os-v1.0.0.zip" -OutFile "obsidian-os.zip"
# Expand-Archive -Path "obsidian-os.zip" -DestinationPath "." -Force
```

### Step 7: Directory Structure Setup

```powershell
# Create required directories
$directories = @(
    "data\postgres",
    "data\redis",
    "data\prometheus",
    "data\grafana",
    "data\alertmanager",
    "logs",
    "backups",
    "models",
    "config\ssl",
    "tmp"
)

foreach ($dir in $directories) {
    New-Item -ItemType Directory -Path "C:\obsidian-os\$dir" -Force
}

Write-Host "Directory structure created successfully" -ForegroundColor Green
```

## Configuration

### Step 1: Environment Variables

Create the main environment file:

```powershell
# Generate secure passwords
$dbPassword = -join ((1..32) | ForEach {[char]((65..90) + (97..122) + (48..57) | Get-Random)})
$redisPassword = -join ((1..32) | ForEach {[char]((65..90) + (97..122) + (48..57) | Get-Random)})
$secretKey = -join ((1..64) | ForEach {[char]((65..90) + (97..122) + (48..57) | Get-Random)})
$jwtSecret = -join ((1..32) | ForEach {[char]((65..90) + (97..122) + (48..57) | Get-Random)})
$grafanaPassword = -join ((1..16) | ForEach {[char]((65..90) + (97..122) + (48..57) | Get-Random)})

# Create .env file
$envContent = @"
# Database Configuration
DB_PASSWORD=$dbPassword

# Redis Configuration
REDIS_PASSWORD=$redisPassword

# Application Security
SECRET_KEY=$secretKey
JWT_SECRET=$jwtSecret

# Monitoring
GRAFANA_PASSWORD=$grafanaPassword

# Optional: External integrations
# SLACK_WEBHOOK=https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK
# PAGERDUTY_KEY=your_pagerduty_integration_key_here

# Optional: Remote backup
# REMOTE_BACKUP_URL=s3://your-backup-bucket/obsidian-os
# REMOTE_BACKUP_KEY=your_backup_encryption_key_here
"@

Set-Content -Path "C:\obsidian-os\.env" -Value $envContent -Encoding UTF8

# Secure the environment file
$acl = Get-Acl "C:\obsidian-os\.env"
$acl.SetAccessRuleProtection($true, $false)
$accessRule = New-Object System.Security.AccessControl.FileSystemAccessRule(
    [System.Security.Principal.WindowsIdentity]::GetCurrent().Name,
    "FullControl",
    "Allow"
)
$acl.SetAccessRule($accessRule)
Set-Acl -Path "C:\obsidian-os\.env" -AclObject $acl

Write-Host "Environment file created with secure passwords" -ForegroundColor Green
```

### Step 2: SSL Certificate Generation

#### Option A: Using PowerShell (Self-Signed)

```powershell
# Generate self-signed certificate
$cert = New-SelfSignedCertificate -DnsName "localhost" -CertStoreLocation "cert:\LocalMachine\My" -KeyLength 4096 -NotAfter (Get-Date).AddYears(1)

# Export certificate
$certPassword = ConvertTo-SecureString -String "ObsidianOS2024!" -Force -AsPlainText
$pfxPath = "C:\obsidian-os\config\ssl\cert.pfx"
Export-PfxCertificate -Cert $cert -FilePath $pfxPath -Password $certPassword

Write-Host "Self-signed certificate generated: $pfxPath" -ForegroundColor Green
Write-Host "Certificate password: ObsidianOS2024!" -ForegroundColor Yellow
```

#### Option B: Using OpenSSL (if installed)

```powershell
# Navigate to SSL directory
Set-Location "C:\obsidian-os\config\ssl"

# Generate private key
& openssl genrsa -out key.pem 4096

# Generate certificate signing request
& openssl req -new -key key.pem -out cert.csr -subj "/C=US/ST=CA/L=San Francisco/O=ObsidianOS/CN=localhost"

# Generate self-signed certificate
& openssl x509 -req -days 365 -in cert.csr -signkey key.pem -out cert.pem

# Clean up
Remove-Item cert.csr

Write-Host "OpenSSL certificates generated successfully" -ForegroundColor Green
```

### Step 3: Configuration Files

```powershell
# Copy production configuration
Copy-Item "deployment\config_templates\prod.yml" "config\production.yml"

# Copy Docker Compose file
Copy-Item "deployment\docker-compose.prod.yml" "docker-compose.yml"

# Copy other configuration files
Copy-Item "deployment\nginx.conf" "config\"
Copy-Item "deployment\prometheus.yml" "config\"
Copy-Item "deployment\alert_rules.yml" "config\"

Write-Host "Configuration files copied successfully" -ForegroundColor Green
```

### Step 4: Model Preparation (Optional)

```powershell
# Create models directory structure
$modelDirs = @("alpha", "omega", "specialized\sentinel", "specialized\interpreter", "specialized\architect", "specialized\warden", "specialized\chronicler", "specialized\umbra")

foreach ($dir in $modelDirs) {
    New-Item -ItemType Directory -Path "C:\obsidian-os\models\$dir" -Force
}

# Download pre-trained models (adjust URLs as needed)
# Note: Replace with actual model download URLs
Write-Host "Model directories created. Download models manually or via your model repository." -ForegroundColor Yellow
```

## Deployment

### Automated Deployment (Recommended)

```powershell
# Navigate to ObsidianOS directory
Set-Location "C:\obsidian-os"

# Run automated deployment script
.\deployment\scripts\deploy.ps1 -Environment production

# For staging deployment
# .\deployment\scripts\deploy.ps1 -Environment staging

# For development deployment
# .\deployment\scripts\deploy.ps1 -Environment development
```

### Manual Deployment Steps

If you prefer manual deployment or need to troubleshoot:

#### Step 1: Pre-deployment Validation

```powershell
# Validate Docker Compose configuration
docker-compose config

# Check system resources
Get-WmiObject -Class Win32_ComputerSystem | Select-Object TotalPhysicalMemory
Get-WmiObject -Class Win32_LogicalDisk -Filter "DeviceID='C:'" | Select-Object Size, FreeSpace

# Verify Docker installation
docker --version
docker-compose --version
```

#### Step 2: Pull Docker Images

```powershell
# Pull required Docker images
docker-compose pull

Write-Host "Docker images pulled successfully" -ForegroundColor Green
```

#### Step 3: Start Infrastructure Services

```powershell
# Start database and cache first
docker-compose up -d postgres redis

# Wait for services to initialize
Start-Sleep -Seconds 30

# Start monitoring services
docker-compose up -d prometheus grafana alertmanager

Write-Host "Infrastructure services started" -ForegroundColor Green
```

#### Step 4: Start Application Services

```powershell
# Start main application
docker-compose up -d obsidian-core

# Start reverse proxy
docker-compose up -d nginx

Write-Host "Application services started" -ForegroundColor Green
```

## Post-Deployment Verification

### Step 1: System Health Checks

```powershell
# Run comprehensive health check
.\deployment\scripts\health_check.ps1 -Comprehensive

# Check specific component
# .\deployment\scripts\health_check.ps1 -Component "super_ai_alpha"
```

### Step 2: Service Verification

```powershell
# Check container status
docker-compose ps

# Test HTTP endpoints
$endpoints = @(
    "http://localhost/health",
    "http://localhost/api/v1/status",
    "http://localhost:3000",
    "http://localhost:9090"
)

foreach ($endpoint in $endpoints) {
    try {
        $response = Invoke-WebRequest -Uri $endpoint -TimeoutSec 10 -UseBasicParsing
        Write-Host "✓ $endpoint - Status: $($response.StatusCode)" -ForegroundColor Green
    }
    catch {
        Write-Host "✗ $endpoint - Error: $($_.Exception.Message)" -ForegroundColor Red
    }
}
```

### Step 3: Performance Validation

```powershell
# Check Docker container resource usage
docker stats --no-stream

# Check Windows performance counters
Get-Counter "\Processor(_Total)\% Processor Time"
Get-Counter "\Memory\Available MBytes"
```

## Windows-Specific Considerations

### Docker Desktop Configuration

1. **Resource Allocation**: Allocate sufficient resources to Docker Desktop:

   - Memory: At least 16GB (32GB recommended)
   - CPU: At least 8 cores
   - Disk: At least 100GB

2. **WSL 2 Integration**: Ensure WSL 2 integration is enabled for your Linux distribution

3. **File Sharing**: Configure file sharing for the ObsidianOS directory if needed

### Windows Defender Configuration

```powershell
# Add exclusions for Docker and ObsidianOS directories
Add-MpPreference -ExclusionPath "C:\obsidian-os"
Add-MpPreference -ExclusionPath "C:\ProgramData\Docker"
Add-MpPreference -ExclusionPath "C:\Users\$env:USERNAME\.docker"

# Add exclusions for Docker processes
Add-MpPreference -ExclusionProcess "dockerd.exe"
Add-MpPreference -ExclusionProcess "docker.exe"
Add-MpPreference -ExclusionProcess "com.docker.backend.exe"
```

### Performance Optimization

```powershell
# Disable Windows Search indexing for Docker directories
$indexer = Get-WmiObject -Class Win32_Volume -Filter "DriveLetter='C:'"
$indexer.IndexingEnabled = $false
$indexer.Put()

# Set high performance power plan
powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c
```

### Scheduled Tasks for Maintenance

```powershell
# Create scheduled task for daily health checks
$action = New-ScheduledTaskAction -Execute "PowerShell.exe" -Argument "-File C:\obsidian-os\deployment\scripts\health_check.ps1 -Comprehensive"
$trigger = New-ScheduledTaskTrigger -Daily -At "08:00AM"
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName "ObsidianOS Health Check" -Action $action -Trigger $trigger -Settings $settings -User "SYSTEM"

# Create scheduled task for weekly backups
$backupAction = New-ScheduledTaskAction -Execute "PowerShell.exe" -Argument "-File C:\obsidian-os\deployment\scripts\backup.ps1"
$backupTrigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At "02:00AM"
Register-ScheduledTask -TaskName "ObsidianOS Weekly Backup" -Action $backupAction -Trigger $backupTrigger -Settings $settings -User "SYSTEM"
```

## Troubleshooting

### Common Windows Issues

#### Docker Desktop Won't Start

```powershell
# Check Hyper-V status
Get-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V

# Check WSL 2 status
wsl --status

# Restart Docker Desktop service
Restart-Service -Name "com.docker.service"
```

#### Port Conflicts

```powershell
# Check what's using a specific port
netstat -ano | findstr :8080

# Kill process using port (replace PID with actual process ID)
taskkill /PID <PID> /F
```

#### Permission Issues

```powershell
# Run PowerShell as Administrator
Start-Process PowerShell -Verb RunAs

# Fix Docker Desktop permissions
icacls "C:\ProgramData\Docker" /grant Users:F /T
```

#### WSL 2 Issues

```powershell
# Restart WSL
wsl --shutdown
wsl

# Update WSL kernel
wsl --update
```

### Performance Issues

#### High Memory Usage

```powershell
# Limit Docker Desktop memory usage
# Edit Docker Desktop settings or .wslconfig file:
# [wsl2]
# memory=16GB
# processors=8
```

#### Slow File I/O

```powershell
# Move Docker data to faster drive
# Stop Docker Desktop
# Move C:\ProgramData\Docker to SSD
# Create junction: mklink /J "C:\ProgramData\Docker" "D:\Docker"
```

### Log Analysis

```powershell
# View Docker Desktop logs
Get-Content "$env:APPDATA\Docker\log.txt" -Tail 50

# View container logs
docker-compose logs obsidian-core

# View Windows Event Logs
Get-EventLog -LogName Application -Source Docker* -Newest 10
```

## Support and Documentation

- **Windows-specific issues**: Check Docker Desktop documentation
- **WSL 2 issues**: Consult Microsoft WSL documentation
- **PowerShell help**: Use `Get-Help` cmdlet for script assistance
- **System logs**: Use Event Viewer for Windows system logs
- **Performance monitoring**: Use Task Manager and Resource Monitor

For additional support, consult the main troubleshooting guide and operational runbooks in the deployment directory.
