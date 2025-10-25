#!/bin/bash

# ObsidianOS Production Deployment Script
set -e

# Configuration
ENVIRONMENT=${1:-production}
CONFIG_DIR="./config"
DEPLOYMENT_DIR="./deployment"

echo "🚀 Starting ObsidianOS deployment for environment: $ENVIRONMENT"

# Validate environment
if [[ ! "$ENVIRONMENT" =~ ^(development|staging|production)$ ]]; then
    echo "❌ Invalid environment. Use: development, staging, or production"
    exit 1
fi

# Create necessary directories
echo "📁 Creating deployment directories..."
mkdir -p logs data config deployment/ssl

# Generate SSL certificates if they don't exist
if [ ! -f "deployment/ssl/cert.pem" ]; then
    echo "🔐 Generating self-signed SSL certificates..."
    openssl req -x509 -newkey rsa:4096 -keyout deployment/ssl/key.pem -out deployment/ssl/cert.pem -days 365 -nodes -subj "/C=US/ST=State/L=City/O=ObsidianOS/CN=localhost"
fi

# Set environment variables
export OBSIDIAN_ENV=$ENVIRONMENT
export REDIS_PASSWORD=${REDIS_PASSWORD:-$(openssl rand -base64 32)}
export GRAFANA_PASSWORD=${GRAFANA_PASSWORD:-$(openssl rand -base64 16)}

# Create environment file
cat > .env << EOF
OBSIDIAN_ENV=$ENVIRONMENT
REDIS_PASSWORD=$REDIS_PASSWORD
GRAFANA_PASSWORD=$GRAFANA_PASSWORD
EOF

echo "🔧 Environment variables configured"

# Build and start services
echo "🏗️  Building Docker images..."
docker-compose build --no-cache

echo "🚀 Starting services..."
docker-compose up -d

# Wait for services to be healthy
echo "⏳ Waiting for services to be healthy..."
sleep 30

# Check service health
echo "🏥 Checking service health..."
docker-compose ps

# Verify ObsidianOS is responding
echo "🔍 Verifying ObsidianOS health..."
if curl -f -k https://localhost/health > /dev/null 2>&1; then
    echo "✅ ObsidianOS is healthy and responding"
else
    echo "❌ ObsidianOS health check failed"
    docker-compose logs obsidian-os
    exit 1
fi

echo "🎉 Deployment completed successfully!"
echo "📊 Grafana dashboard: http://localhost:3000 (admin/$GRAFANA_PASSWORD)"
echo "📈 Prometheus: http://localhost:9091"
echo "🌐 ObsidianOS API: https://localhost"

# Display important information
echo ""
echo "🔑 Important Information:"
echo "- Redis password: $REDIS_PASSWORD"
echo "- Grafana password: $GRAFANA_PASSWORD"
echo "- SSL certificates: deployment/ssl/"
echo "- Logs directory: ./logs"
echo "- Data directory: ./data"