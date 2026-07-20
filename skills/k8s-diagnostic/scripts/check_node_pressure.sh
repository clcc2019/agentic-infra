#!/bin/bash
# 检查节点资源压力
# 用法: check_node_pressure.sh [node_name]

NODE_NAME="${1:-}"

if [ -n "$NODE_NAME" ]; then
    echo "=== Node: $NODE_NAME ==="
    kubectl describe node "$NODE_NAME" | grep -A5 "Conditions:" || true
    echo "---"
    kubectl top node "$NODE_NAME" 2>/dev/null || echo "metrics-server unavailable"
else
    echo "=== Node Conditions ==="
    kubectl get nodes -o custom-columns=NAME:.metadata.name,STATUS:.status.conditions[-1].type,READY:.status.conditions[-1].status
    echo ""
    echo "=== Node Resources ==="
    kubectl top nodes 2>/dev/null || echo "metrics-server unavailable"
fi
