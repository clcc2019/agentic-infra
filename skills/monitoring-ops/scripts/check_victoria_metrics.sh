#!/bin/bash
# Check VictoriaMetrics status
# Usage: check_victoria_metrics.sh [namespace]

NAMESPACE="${1:-monitoring}"

echo "=== VictoriaMetrics Pods ==="
kubectl get pods -n "$NAMESPACE" -l 'app.kubernetes.io/name in (vmsingle,vmselect,vminsert,vmstorage,vmagent,vmalert)' -o wide 2>/dev/null
echo ""

echo "=== VictoriaMetrics Services ==="
kubectl get svc -n "$NAMESPACE" -l 'app.kubernetes.io/name in (vmsingle,vmselect,vminsert,vmstorage)' 2>/dev/null
echo ""

echo "=== VictoriaMetrics PVC ==="
kubectl get pvc -n "$NAMESPACE" -l 'app.kubernetes.io/name in (vmsingle,vmstorage)' 2>/dev/null
