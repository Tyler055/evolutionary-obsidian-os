#!/bin/bash

# ObsidianOS Restore Script
set -e

BACKUP_FILE=${1}

if [ -z "$BACKUP_FILE" ]; then
    echo "❌ Usage: $0 <backup_file.tar.gz>"
    echo "Available backups:"
    ls -la ./backups/*.tar.gz 2>/dev/null || echo "No backups found"
    exit 1
fi

if [ ! -f "$BACKUP_FILE" ]; then
    echo "❌ Backup file not found: $BACKUP_FILE"
    exit 1
fi

echo "🔄 Starting ObsidianOS restore from: $BACKUP_FILE"

# Stop services
echo "⏹️  Stopping services..."
docker-compose down

# Extract backup
RESTORE_DIR="./restore_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$RESTORE_DIR"
tar xzf "$BACKUP_FILE" -C "$RESTORE_DIR" --strip-components=1

echo "📁 Backup extracted to: $RESTORE_DIR"

# Restore application data
echo "📂 Restoring application data..."
cp -r "$RESTORE_DIR/data" ./
cp -r "$RESTORE_DIR/config" ./
cp -r "$RESTORE_DIR/logs" ./

# Restore environment
if [ -f "$RESTORE_DIR/.env" ]; then
    cp "$RESTORE_DIR/.env" ./
    echo "🔧 Environment variables restored"
fi

# Restore Docker volumes
echo "🐳 Restoring Docker volumes..."
docker volume create obsidian-os_redis-data
docker volume create obsidian-os_prometheus-data  
docker volume create obsidian-os_grafana-data

docker run --rm -v obsidian-os_redis-data:/data -v "$PWD/$RESTORE_DIR":/backup alpine tar xzf /backup/redis-data.tar.gz -C /data
docker run --rm -v obsidian-os_prometheus-data:/data -v "$PWD/$RESTORE_DIR":/backup alpine tar xzf /backup/prometheus-data.tar.gz -C /data
docker run --rm -v obsidian-os_grafana-data:/data -v "$PWD/$RESTORE_DIR":/backup alpine tar xzf /backup/grafana-data.tar.gz -C /data

# Start services
echo "🚀 Starting services..."
docker-compose up -d

# Wait for services
echo "⏳ Waiting for services to start..."
sleep 30

# Restore system state if available
if [ -f "$RESTORE_DIR/system_snapshot.json" ]; then
    echo "📸 Restoring system snapshot..."
    python -c "
from obsidian_os.core.golden_image_recovery import GoldenImageRecovery
recovery = GoldenImageRecovery()
recovery.restore_snapshot('$RESTORE_DIR/system_snapshot.json')
print('System snapshot restored')
" || echo "⚠️  System snapshot restore failed"
fi

# Verify health
echo "🏥 Verifying system health..."
sleep 10
if curl -f -k https://localhost/health > /dev/null 2>&1; then
    echo "✅ Restore completed successfully!"
else
    echo "❌ System health check failed after restore"
    docker-compose logs obsidian-os
fi

# Cleanup
rm -rf "$RESTORE_DIR"

echo "🎉 Restore process completed"