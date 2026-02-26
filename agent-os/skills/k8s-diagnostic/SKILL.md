---
name: k8s-diagnostic
description: |
  Kubernetes 集群诊断技能。用于 Pod 异常排查、节点故障诊断、资源压力分析、
  CrashLoopBackOff、OOMKilled、Pending、Evicted 等问题定位。
  触发场景：Pod 重启、Pod 崩溃、节点 NotReady、资源不足、调度失败、健康检查失败、驱逐。
allowed-tools: analyze_pod_status get_cluster_metrics get_node_info query_cluster_events query_pod_logs query_prometheus_metric
---

# Kubernetes 诊断指南

## Pod 异常诊断

### CrashLoopBackOff
1. 查看 Pod 事件：`query_cluster_events(namespace=X)`
2. 查看容器上次退出码和原因：`analyze_pod_status(namespace=X, pod_name=Y)`
3. 查看崩溃前日志：`query_pod_logs(cluster, namespace, pod, keyword="error")`
4. 常见原因：
   - 退出码 137：OOMKilled（内存不足）
   - 退出码 1：应用错误
   - 退出码 143：SIGTERM（被优雅终止）

### OOMKilled
1. 确认内存 Limit 设置：`analyze_pod_status`
2. 查看内存使用趋势：
   ```promql
   container_memory_working_set_bytes{pod="X",container="Y"}
   ```
3. 对比 Limit 和实际使用峰值
4. 建议：调整 memory limit 或优化应用内存使用

### Pending
1. 查看调度事件：`query_cluster_events(namespace=X, reason="FailedScheduling")`
2. 常见原因：
   - 资源不足：检查节点可分配资源
   - 节点亲和性：检查 nodeSelector/affinity
   - PVC 未绑定：检查 StorageClass 和 PV
   - 污点容忍：检查 tolerations

### ImagePullBackOff
1. 查看事件详情
2. 检查镜像名称和 tag 是否正确
3. 检查镜像仓库认证（imagePullSecrets）
4. 检查网络连通性

## 节点诊断

### NotReady
1. 查看节点状态和条件：`get_node_info(cluster, node_name=X)`
2. 查看节点事件：`query_cluster_events(namespace="", reason="NodeNotReady")`
3. 检查资源压力：
   ```promql
   # 内存压力
   kube_node_status_condition{condition="MemoryPressure",status="true"}
   # 磁盘压力
   kube_node_status_condition{condition="DiskPressure",status="true"}
   # PID 压力
   kube_node_status_condition{condition="PIDPressure",status="true"}
   ```
4. 检查 kubelet 状态和日志

### 资源压力
```promql
# 节点 CPU 使用率 TOP 10
topk(10, 100 - avg by(instance)(rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)

# 节点内存使用率 TOP 10
topk(10, (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100)

# 磁盘使用率
(1 - node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"}) * 100
```

## 诊断决策树

```
Pod 异常
├── Status: CrashLoopBackOff
│   ├── Exit Code 137 → OOMKilled → 检查内存 Limit
│   ├── Exit Code 1 → 应用错误 → 查看日志
│   └── Exit Code 143 → SIGTERM → 检查 Liveness Probe
├── Status: Pending
│   ├── FailedScheduling → 资源不足/亲和性
│   └── PVC Pending → StorageClass 问题
├── Status: ImagePullBackOff
│   ├── 认证失败 → imagePullSecrets
│   └── 镜像不存在 → 检查 image:tag
└── Status: Running but Not Ready
    ├── Readiness Probe 失败 → 检查探针配置
    └── 初始化未完成 → 检查 initContainers
```
