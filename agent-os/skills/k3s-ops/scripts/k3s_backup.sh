#!/bin/bash
# K3s backup script
# Usage: k3s_backup.sh [snapshot_name]

set -euo pipefail

SNAPSHOT_NAME="${1:-backup-$(date +%Y%m%d-%H%M%S)}"

echo "=== Creating etcd snapshot ==="
k3s etcd-snapshot save --name "$SNAPSHOT_NAME"
echo "Snapshot created: $SNAPSHOT_NAME"

echo ""
echo "=== All snapshots ==="
k3s etcd-snapshot ls

echo ""
echo "=== Backing up config files ==="
BACKUP_DIR="/tmp/k3s-backup-$(date +%Y%m%d)"
mkdir -p "$BACKUP_DIR"
cp -r /etc/rancher/k3s/ "$BACKUP_DIR/config/" 2>/dev/null || true
cp /var/lib/rancher/k3s/server/node-token "$BACKUP_DIR/" 2>/dev/null || true
echo "Config backed up to: $BACKUP_DIR"
ls -la "$BACKUP_DIR/"
