#!/bin/bash
# K3s Agent auto-install script
# Usage: install_k3s_agent.sh <SERVER_URL> <NODE_TOKEN> [--channel <channel>]

set -euo pipefail

SERVER_URL="${1:?Usage: $0 <SERVER_URL> <NODE_TOKEN> [--channel <channel>]}"
NODE_TOKEN="${2:?Usage: $0 <SERVER_URL> <NODE_TOKEN> [--channel <channel>]}"
CHANNEL="stable"

shift 2
while [[ $# -gt 0 ]]; do
    case $1 in
        --channel) CHANNEL="$2"; shift 2 ;;
        *) shift ;;
    esac
done

echo "=== Pre-flight checks ==="
echo "OS: $(cat /etc/os-release 2>/dev/null | grep PRETTY_NAME | cut -d= -f2 | tr -d '"')"
echo "Kernel: $(uname -r)"
echo "CPU: $(nproc) cores"
echo "Memory: $(free -h | awk '/Mem:/{print $2}')"
echo "Server: $SERVER_URL"

echo ""
echo "=== Testing connectivity to server ==="
SERVER_HOST=$(echo "$SERVER_URL" | sed 's|https://||' | cut -d: -f1)
if timeout 5 bash -c "echo > /dev/tcp/$SERVER_HOST/6443" 2>/dev/null; then
    echo "Server reachable on port 6443"
else
    echo "WARNING: Cannot reach server on port 6443"
fi

echo ""
echo "=== Installing K3s Agent ==="
curl -sfL https://get.k3s.io | \
    INSTALL_K3S_CHANNEL=$CHANNEL \
    K3S_URL="$SERVER_URL" \
    K3S_TOKEN="$NODE_TOKEN" \
    sh -

echo ""
echo "=== K3s Agent Status ==="
systemctl status k3s-agent --no-pager -l || true
echo ""
echo "Agent installed. Check 'k3s kubectl get nodes' on server to verify."
