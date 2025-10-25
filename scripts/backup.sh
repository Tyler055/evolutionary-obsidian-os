#!/bin/bash

# ObsidianOS Backup Script
set -e

BACKUP_DIR="./backups/$(date +%Y%m%d_%H%M%S)"
RETENTION_DAYS=${RETENTION_DAYS:-30}

echo "💾 Starting ObsidianOS backup..."

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Backup application data
echo "📁 Backing up application data..."
cp -r ./data "$BACKUP_DIR/"
cp -r ./config "$BACKUP_DIR/"
cp -r ./logs "$BACKUP_DIR/"

# Backup Docker volumes
echo "🐳 Backing up Docker volumes..."
docker run --rm -v obsidian-os_redis-data:/data -v "$PWD/$BACKUP_DIR":/backup alpine tar czf /backup/redis-data.tar.gz -C /data .
docker run --rm -v obsidian-os_prometheus-data:/data -v "$PWD/$BACKUP_DIR":/backup alpine tar czf /backup/prometheus-data.tar.gz -C /data .
docker run --rm -v obsidian-os_grafana-data:/data -v "$PWD/$BACKUP_DIR":/backup alpine tar czf /backup/grafana-data.tar.gz -C /data .

# Backup system state
echo "🔧 Backing up system state..."
docker-compose config > "$BACKUP_DIR/docker-compose.yml"
cp .env "$BACKUP_DIR/" 2>/dev/null || echo "No .env file found"

# Create system snapshot
echo "📸 Creating system snapshot..."
python -c "
from obsidian_os.core.golden_image_recovery import GoldenImageRecovery
recovery = GoldenImageRecovery()
recovery.create_snapshot('$BACKUP_DIR/system_snapshot.json')
print('System snapshot created')
" || echo "⚠️  System snapshot failed - service may not be running"

# Compress backup
echo "🗜️  Compressing backup..."
tar czf "${BACKUP_DIR}.tar.gz" -C "$(dirname "$BACKUP_DIR")" "$(basename "$BACKUP_DIR")"
rm -rf "$BACKUP_DIR"

# Clean old backups
echo "🧹 Cleaning old backups..."
find ./backups -name "*.tar.gz" -mtime +$RETENTION_DAYS -delete

echo "✅ Backup completed: ${BACKUP_DIR}.tar.gz"
echo "📊 Backup size: $(du -h "${BACKUP_DIR}.tar.gz" | cut -f1)"