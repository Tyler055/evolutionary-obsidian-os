# ObsidianOS Production Deployment Script (PowerShell)
param(
    [string]$Environment = "production"
)

$ErrorActionPreference = "Stop"

Write-Host "🚀 Starting ObsidianOS deployment for environment: $Environment" -ForegroundColor Green

# Validate environment
if ($Environment -notin @("development", "staging", "production")) {
    Write-Host "❌ Invalid environment. Use: development, staging, or production" -ForegroundColor Red
    exit 1
}

# Create necessary directories
Write-Host "📁 Creating deployment directories..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path "logs", "data", "config", "deployment\ssl" | Out-Null

# Generate SSL certificates if they don't exist
if (-not (Test-Path "deployment\ssl\cert.pem")) {
    Write-Host "🔐 Generating self-signed SSL certificates..." -ForegroundColor Yellow
    & openssl req -x509 -newkey rsa:4096 -keyout deployment\ssl\key.pem -out deployment\ssl\cert.pem -days 365 -nodes -subj "/C=US/ST=State/L=City/O=ObsidianOS/CN=localhost"
}

# Set environment variables
$env:OBSIDIAN_ENV = $Environment
if (-not $env:REDIS_PASSWORD) {
    $env:REDIS_PASSWORD = [System.Convert]::ToBase64String([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(24))
}
if (-not $env:GRAFANA_PASSWORD) {
    $env:GRAFANA_PASSWORD = [System.Convert]::ToBase64String([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(12))
}

# Create environment file
@"
OBSIDIAN_ENV=$($env:OBSIDIAN_ENV)
REDIS_PASSWORD=$($env:REDIS_PASSWORD)
GRAFANA_PASSWORD=$($env:GRAFANA_PASSWORD)
"@ | Out-File -FilePath ".env" -Encoding UTF8

Write-Host "🔧 Environment variables configured" -ForegroundColor Green

# Build and start services
Write-Host "🏗️  Building Docker images..." -ForegroundColor Yellow
& docker-compose build --no-cache

Write-Host "🚀 Starting services..." -ForegroundColor Yellow
& docker-compose up -d

# Wait for services to be healthy
Write-Host "⏳ Waiting for services to be healthy..." -ForegroundColor Yellow
Start-Sleep -Seconds 30

# Check service health
Write-Host "🏥 Checking service health..." -ForegroundColor Yellow
& docker-compose ps

# Verify ObsidianOS is responding
Write-Host "🔍 Verifying ObsidianOS health..." -ForegroundColor Yellow
try {
    Invoke-WebRequest -Uri "https://localhost/health" -SkipCertificateCheck -TimeoutSec 10 | Out-Null
    Write-Host "✅ ObsidianOS is healthy and responding" -ForegroundColor Green
} catch {
    Write-Host "❌ ObsidianOS health check failed" -ForegroundColor Red
    & docker-compose logs obsidian-os
    exit 1
}

Write-Host "🎉 Deployment completed successfully!" -ForegroundColor Green
Write-Host "📊 Grafana dashboard: http://localhost:3000 (admin/$($env:GRAFANA_PASSWORD))" -ForegroundColor Cyan
Write-Host "📈 Prometheus: http://localhost:9091" -ForegroundColor Cyan
Write-Host "🌐 ObsidianOS API: https://localhost" -ForegroundColor Cyan

Write-Host ""
Write-Host "🔑 Important Information:" -ForegroundColor Yellow
Write-Host "- Redis password: $($env:REDIS_PASSWORD)"
Write-Host "- Grafana password: $($env:GRAFANA_PASSWORD)"
Write-Host "- SSL certificates: deployment\ssl\"
Write-Host "- Logs directory: .\logs"
Write-Host "- Data directory: .\data"