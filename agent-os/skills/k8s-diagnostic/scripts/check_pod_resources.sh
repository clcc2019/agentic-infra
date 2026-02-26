#!/bin/bash
# 检查 Pod 资源使用情况
# 用法: check_pod_resources.sh <namespace> [pod_name]

NAMESPACE="${1:?Usage: $0 <namespace> [pod_name]}"
POD_NAME="${2:-}"

if [ -n "$POD_NAME" ]; then
    kubectl top pod "$POD_NAME" -n "$NAMESPACE" --containers 2>/dev/null || echo "Error: metrics-server may not be available"
    echo "---"
    kubectl get pod "$POD_NAME" -n "$NAMESPACE" -o jsonpath='{range .spec.containers[*]}Container: {.name}
  CPU Request: {.resources.requests.cpu}
  CPU Limit: {.resources.limits.cpu}
  Memory Request: {.resources.requests.memory}
  Memory Limit: {.resources.limits.memory}
{end}'
else
    kubectl top pods -n "$NAMESPACE" --sort-by=memory 2>/dev/null || echo "Error: metrics-server may not be available"
fi
