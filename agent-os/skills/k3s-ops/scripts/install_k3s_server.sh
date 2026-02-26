#!/bin/bash
# K3s Server 自动安装脚本
# 用法: install_k3s_server.sh [选项]
#   --tls-san <IP>         额外 TLS SAN
#   --disable-traefik      禁用 Traefik
#   --disable-servicelb    禁用 ServiceLB
#   --cluster-init         启用嵌入式 etcd (HA)
#   --channel <channel>    安装通道 (stable/latest/v1.28)

set -euo pipefail

TLS_SAN=""
EXTRA_ARGS=""
CHANNEL="stable"

while [[ $# -gt 0 ]]; do
    case $1 in
        --tls-san) TLS_SAN="$2"; shift 2 ;;
        --disable-traefik) EXTRA_ARGS="$EXTRA_ARGS --disable traefik"; shift ;;
        --disable-servicelb) EXTRA_ARGS="$EXTRA_ARGS --disable servicelb"; shift ;;
        --cluster-init) EXTRA_ARGS="$EXTRA_ARGS --cluster-init"; shift ;;
        --channel) CHANNEL="$2"; shift 2 ;;
        *) echo "Unknown: $1"; exit 1 ;;
    esac
done

echo "=== Pre-flight checks ==="
echo "OS: $(cat /etc/os-release 2>/dev/null | grep PRETTY_NAME | cut -d= -f2 | tr -d '"')"
echo "Kernel: $(uname -r)"
echo "CPU: $(nproc) cores"
echo "Memory: $(free -h | awk '/Mem:/{print $2}')"
echo "Disk: $(df -h / | awk 'NR==2{print $4}') available"

if ss -tlnp | grep -q ':6443 '; then
    echo "WARNING: Port 6443 already in use"
fi

echo ""
echo "=== Installing K3s Server ==="
INSTALL_CMD="curl -sfL https://get.k3s.io | INSTALL_K3S_CHANNEL=$CHANNEL sh -s - server --write-kubeconfig-mode 644"

if [ -n "$TLS_SAN" ]; then
    INSTALL_CMD="$INSTALL_CMD --tls-san $TLS_SAN"
fi
INSTALL_CMD="$INSTALL_CMD $EXTRA_ARGS"

echo "Command: $INSTALL_CMD"
eval "$INSTALL_CMD"

echo ""
echo "=== Waiting for K3s to be ready ==="
for i in $(seq 1 30); do
    if k3s kubectl get nodes &>/dev/null; then
        echo "K3s is ready!"
        break
    fi
    echo "  Waiting... ($i/30)"
    sleep 5
done

echo ""
echo "=== Cluster Status ==="
k3s kubectl get nodes -o wide
echo ""
k3s kubectl get pods -A

echo ""
echo "=== Node Token ==="
cat /var/lib/rancher/k3s/server/node-token

echo ""
echo "=== Kubeconfig ==="
echo "File: /etc/rancher/k3s/k3s.yaml"
echo "Export: export KUBECONFIG=/etc/rancher/k3s/k3s.yaml"
