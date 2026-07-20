#!/bin/bash
# K3s cluster health check script
# Usage: k3s_health_check.sh

set -uo pipefail

echo "=== K3s Service Status ==="
if systemctl is-active k3s &>/dev/null; then
    echo "k3s server: ACTIVE"
elif systemctl is-active k3s-agent &>/dev/null; then
    echo "k3s agent: ACTIVE"
else
    echo "k3s: INACTIVE"
fi

echo ""
echo "=== K3s Version ==="
k3s --version 2>/dev/null || echo "k3s not installed"

echo ""
echo "=== Nodes ==="
k3s kubectl get nodes -o wide 2>/dev/null || echo "Cannot reach cluster"

echo ""
echo "=== System Pods ==="
k3s kubectl get pods -n kube-system -o wide 2>/dev/null || true

echo ""
echo "=== Node Conditions ==="
k3s kubectl get nodes -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{range .status.conditions[*]}{.type}={.status} {end}{"\n"}{end}' 2>/dev/null || true

echo ""
echo "=== Certificate Expiration ==="
for cert in /var/lib/rancher/k3s/server/tls/*.crt 2>/dev/null; do
    [ -f "$cert" ] || continue
    expiry=$(openssl x509 -in "$cert" -noout -enddate 2>/dev/null | cut -d= -f2)
    name=$(basename "$cert")
    echo "  $name: $expiry"
done

echo ""
echo "=== Disk Usage ==="
df -h /var/lib/rancher/k3s/ 2>/dev/null || df -h /

echo ""
echo "=== etcd Snapshots ==="
k3s etcd-snapshot ls 2>/dev/null || echo "Not a server node or SQLite mode"

echo ""
echo "=== Recent Events (Warning) ==="
k3s kubectl get events -A --field-selector type=Warning --sort-by='.lastTimestamp' 2>/dev/null | tail -10 || true
