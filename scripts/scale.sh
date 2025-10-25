#!/bin/bash

# ObsidianOS Horizontal Scaling Script
set -e

REPLICAS=${1:-3}
SERVICE=${2:-obsidian-os}

echo "📈 Scaling $SERVICE to $REPLICAS replicas..."

# Validate inputs
if ! [[ "$REPLICAS" =~ ^[0-9]+$ ]] || [ "$REPLICAS" -lt 1 ]; then
    echo "❌ Invalid replica count. Must be a positive integer."
    exit 1
fi

# Scale the service
docker-compose up -d --scale $SERVICE=$REPLICAS

# Update nginx configuration for load balancing
echo "🔄 Updating load balancer configuration..."

# Generate upstream configuration
UPSTREAM_CONFIG=""
for i in $(seq 1 $REPLICAS); do
    UPSTREAM_CONFIG="$UPSTREAM_CONFIG        server ${SERVICE}-${i}:8080 max_fails=3 fail_timeout=30s;\n"
done

# Create new nginx config with updated upstream
sed "s/server obsidian-os:8080 max_fails=3 fail_timeout=30s;/$UPSTREAM_CONFIG/" deployment/nginx.conf > deployment/nginx.conf.tmp
mv deployment/nginx.conf.tmp deployment/nginx.conf

# Reload nginx configuration
docker-compose exec nginx nginx -s reload

echo "✅ Scaling completed. $SERVICE now has $REPLICAS replicas."
echo "🔍 Current service status:"
docker-compose ps $SERVICE