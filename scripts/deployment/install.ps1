# ObsidianOS Installation Script for Windows PowerShell
# This script automates the installation process for ObsidianOS on Windows

param(
    [switch]$Help,
    [string]$InstallPath = "$env:USERPROFILE\obsidian-os",
    [switch]$SkipDependencies
)

# Colors for output
$Red = "Red"
$Green = "Green"
$Yellow = "Yellow"
$Blue = "Cyan"

function Write-Log {
    param([string]$Message)
    Write-Host "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] $Message" -ForegroundColor $Blue
}

function Write-Success {
    param([string]$Message)
    Write-Host "[SUCCESS] $Message" -ForegroundColor $Green
}

function Write-Error {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor $Red
}

function Write-Warning {
    param([string]$Message)
    Write-Host "[WARNING] $Message" -ForegroundColor $Yellow
}

function Show-Usage {
    Write-Host @"
ObsidianOS Installation Script for Windows

Usage: .\install.ps1 [OPTIONS]

Options:
  -Help                Show this help message
  -InstallPath PATH    Specify installation directory (default: $env:USERPROFILE\obsidian-os)
  -SkipDependencies    Skip dependency installation

Examples:
  .\install.ps1                                    # Standard installation
  .\install.ps1 -InstallPath "C:\ObsidianOS"      # Custom installation path
  .\install.ps1 -SkipDependencies                 # Skip dependency checks
"@
}

function Test-Administrator {
    $currentUser = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($currentUser)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Test-Requirements {
    Write-Log "Checking system requirements..."
    
    # Check Python version
    try {
        $pythonVersion = python --version 2>&1
        if ($pythonVersion -match "Python (\d+)\.(\d+)") {
            $major = [int]$matches[1]
            $minor = [int]$matches[2]
            
            if ($major -ge 3 -and $minor -ge 9) {
                Write-Success "Python $($matches[0]) found"
            } else {
                Write-Error "Python 3.9 or higher is required. Found: $($matches[0])"
                return $false
            }
        } else {
            Write-Error "Could not determine Python version"
            return $false
        }
    } catch {
        Write-Error "Python is not installed or not in PATH"
        return $false
    }
    
    # Check available disk space (minimum 100GB)
    $drive = (Get-Location).Drive
    $freeSpace = (Get-WmiObject -Class Win32_LogicalDisk -Filter "DeviceID='$($drive.Name)'").FreeSpace
    $freeSpaceGB = [math]::Round($freeSpace / 1GB, 2)
    
    if ($freeSpaceGB -ge 100) {
        Write-Success "Sufficient disk space available: $freeSpaceGB GB"
    } elseif ($freeSpaceGB -ge 50) {
        Write-Warning "Limited disk space: $freeSpaceGB GB (100GB recommended)"
    } else {
        Write-Error "Insufficient disk space: $freeSpaceGB GB (minimum 50GB required)"
        return $false
    }
    
    # Check memory (minimum 16GB)
    $totalMemory = (Get-WmiObject -Class Win32_ComputerSystem).TotalPhysicalMemory
    $totalMemoryGB = [math]::Round($totalMemory / 1GB, 2)
    
    if ($totalMemoryGB -ge 16) {
        Write-Success "Sufficient memory available: $totalMemoryGB GB"
    } elseif ($totalMemoryGB -ge 8) {
        Write-Warning "Limited memory: $totalMemoryGB GB (16GB recommended)"
    } else {
        Write-Error "Insufficient memory: $totalMemoryGB GB (minimum 8GB required)"
        return $false
    }
    
    return $true
}

function Install-Dependencies {
    if ($SkipDependencies) {
        Write-Log "Skipping dependency installation"
        return
    }
    
    Write-Log "Installing Python dependencies..."
    
    # Check if pip is available
    try {
        pip --version | Out-Null
        Write-Success "pip is available"
    } catch {
        Write-Error "pip is not available. Please install Python with pip."
        exit 1
    }
    
    # Upgrade pip
    Write-Log "Upgrading pip..."
    python -m pip install --upgrade pip setuptools wheel
    
    Write-Success "Dependencies ready"
}

function New-VirtualEnvironment {
    Write-Log "Creating Python virtual environment..."
    
    $venvPath = Join-Path $InstallPath "obsidian_env"
    
    if (Test-Path $venvPath) {
        Write-Warning "Virtual environment already exists. Removing..."
        Remove-Item -Path $venvPath -Recurse -Force
    }
    
    python -m venv $venvPath
    
    # Activate virtual environment
    $activateScript = Join-Path $venvPath "Scripts\Activate.ps1"
    if (Test-Path $activateScript) {
        & $activateScript
        Write-Success "Virtual environment created and activated"
    } else {
        Write-Error "Failed to create virtual environment"
        exit 1
    }
}

function Get-Repository {
    Write-Log "Cloning ObsidianOS repository..."
    
    $repoPath = Join-Path $InstallPath "obsidian-os"
    
    if (Test-Path $repoPath) {
        Write-Warning "Repository directory already exists. Updating..."
        Set-Location $repoPath
        git pull origin main
        Set-Location ..
    } else {
        # Replace with actual repository URL
        git clone https://github.com/your-org/obsidian-os.git $repoPath
    }
    
    Write-Success "Repository ready"
}

function Install-ObsidianOS {
    Write-Log "Installing ObsidianOS..."
    
    $repoPath = Join-Path $InstallPath "obsidian-os"
    Set-Location $repoPath
    
    # Install in development mode
    pip install -e .
    
    # Verify installation
    try {
        python -c "import obsidian_os; print('ObsidianOS imported successfully')"
        Write-Success "ObsidianOS installed successfully"
    } catch {
        Write-Error "ObsidianOS installation verification failed"
        exit 1
    }
}

function New-DirectoryStructure {
    Write-Log "Creating directory structure..."
    
    $obsidianDir = "$env:USERPROFILE\.obsidian_os"
    $directories = @("config", "data", "logs", "cache", "backups", "keys")
    
    if (-not (Test-Path $obsidianDir)) {
        New-Item -Path $obsidianDir -ItemType Directory -Force | Out-Null
    }
    
    foreach ($dir in $directories) {
        $fullPath = Join-Path $obsidianDir $dir
        if (-not (Test-Path $fullPath)) {
            New-Item -Path $fullPath -ItemType Directory -Force | Out-Null
        }
    }
    
    Write-Success "Directory structure created"
}

function Initialize-Configuration {
    Write-Log "Initializing configuration..."
    
    try {
        python -m obsidian_os.setup.init_config
        Write-Success "Configuration initialized"
    } catch {
        Write-Error "Configuration initialization failed"
        exit 1
    }
}

function New-CryptographicKeys {
    Write-Log "Generating cryptographic keys..."
    
    try {
        python -m obsidian_os.security.setup_keys
        Write-Success "Cryptographic keys generated"
    } catch {
        Write-Error "Key generation failed"
        exit 1
    }
}

function Test-SystemHealth {
    Write-Log "Running system health check..."
    
    try {
        python -m obsidian_os.utils.health_check
        Write-Success "Health check passed"
    } catch {
        Write-Error "Health check failed. Please review the output above."
        exit 1
    }
}

function New-StartupScript {
    Write-Log "Creating startup script..."
    
    $startupScript = "$env:USERPROFILE\.obsidian_os\start_obsidian.ps1"
    
    $scriptContent = @"
# ObsidianOS Startup Script for Windows

# Activate virtual environment
& "$InstallPath\obsidian_env\Scripts\Activate.ps1"

# Change to ObsidianOS directory
Set-Location "$InstallPath\obsidian-os"

# Start ObsidianOS
python -m obsidian_os.main `$args
"@

    Set-Content -Path $startupScript -Value $scriptContent
    Write-Success "Startup script created at $startupScript"
}

function New-WindowsService {
    Write-Log "Creating Windows service configuration..."
    
    # Create NSSM service configuration (if NSSM is available)
    if (Get-Command nssm -ErrorAction SilentlyContinue) {
        $serviceName = "ObsidianOS"
        $startupScript = "$env:USERPROFILE\.obsidian_os\start_obsidian.ps1"
        
        Write-Log "NSSM found. Service can be created with:"
        Write-Host "  nssm install $serviceName powershell.exe" -ForegroundColor Yellow
        Write-Host "  nssm set $serviceName Arguments `"-ExecutionPolicy Bypass -File `"$startupScript`"`"" -ForegroundColor Yellow
        Write-Host "  nssm set $serviceName DisplayName `"ObsidianOS AI Operating System`"" -ForegroundColor Yellow
        Write-Host "  nssm start $serviceName" -ForegroundColor Yellow
    } else {
        Write-Log "NSSM not found. Manual service creation required."
        Write-Log "Consider installing NSSM for Windows service management."
    }
}

# Main installation function
function Start-Installation {
    Write-Host "==========================================" -ForegroundColor Blue
    Write-Host "       ObsidianOS Installation Script     " -ForegroundColor Blue
    Write-Host "==========================================" -ForegroundColor Blue
    Write-Host
    
    if ($Help) {
        Show-Usage
        return
    }
    
    # Check if running as administrator
    if (Test-Administrator) {
        Write-Warning "Running as Administrator. Consider running as regular user for security."
    }
    
    # Create installation directory
    if (-not (Test-Path $InstallPath)) {
        New-Item -Path $InstallPath -ItemType Directory -Force | Out-Null
    }
    
    Set-Location $InstallPath
    
    if (-not (Test-Requirements)) {
        Write-Error "System requirements not met. Please address the issues above."
        exit 1
    }
    
    Install-Dependencies
    New-VirtualEnvironment
    Get-Repository
    Install-ObsidianOS
    New-DirectoryStructure
    Initialize-Configuration
    New-CryptographicKeys
    Test-SystemHealth
    New-StartupScript
    New-WindowsService
    
    Write-Host
    Write-Host "==========================================" -ForegroundColor Green
    Write-Success "ObsidianOS installation completed successfully!"
    Write-Host "==========================================" -ForegroundColor Green
    Write-Host
    Write-Host "Next steps:"
    Write-Host "1. Review configuration files in $env:USERPROFILE\.obsidian_os\config\"
    Write-Host "2. Start ObsidianOS: & `"$env:USERPROFILE\.obsidian_os\start_obsidian.ps1`""
    Write-Host "3. Monitor status: python -m obsidian_os.utils.status"
    Write-Host "4. View documentation: docs\deployment\"
    Write-Host
    Write-Host "For support, see: docs\deployment\TROUBLESHOOTING.md"
}

# Run main function
Start-Installation