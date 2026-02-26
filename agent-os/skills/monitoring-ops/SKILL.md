---
name: monitoring-ops
description: |
  监控运维技能。用于 VictoriaMetrics 指标查询、Prometheus PromQL 分析、AlertManager 告警管理、
  集群健康评估、资源使用率分析、性能瓶颈定位。
  触发场景：指标查询、告警分析、集群巡检、资源使用率、性能问题、容量规划。
allowed-tools: query_prometheus_metric get_alerts get_cluster_metrics get_node_info get_k8s_components_status
---

# 监控运维指南

## 集群健康巡检流程

### 1. 集群概览
```promql
# 节点状态
kube_node_status_condition{condition="Ready",status="true"}

# Pod 状态统计
count(kube_pod_status_phase{phase="Running"})
count(kube_pod_status_phase{phase="Pending"})
count(kube_pod_status_phase{phase="Failed"})
```

### 2. 资源使用率

```promql
# 节点 CPU 使用率
100 - (avg by(instance)(rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)

# 节点内存使用率
(1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100

# Pod CPU 使用率 (基于 Limit)
sum(rate(container_cpu_usage_seconds_total{container!=""}[5m])) by (pod, namespace) 
/ sum(kube_pod_container_resource_limits{resource="cpu"}) by (pod, namespace) * 100

# Pod 内存使用率 (基于 Limit)  
sum(container_memory_working_set_bytes{container!=""}) by (pod, namespace)
/ sum(kube_pod_container_resource_limits{resource="memory"}) by (pod, namespace) * 100
```

### 3. 关键指标阈值

| 指标 | 警告 | 严重 | 说明 |
|------|------|------|------|
| CPU 使用率 | >70% | >85% | 持续 5 分钟 |
| 内存使用率 | >75% | >90% | 持续 5 分钟 |
| 磁盘使用率 | >80% | >90% | 单次检查 |
| Pod 重启次数 | >3 | >10 | 最近 1 小时 |
| PVC 使用率 | >80% | >90% | 单次检查 |

### 4. API Server 健康

```promql
# API Server 请求延迟 P99
histogram_quantile(0.99, rate(apiserver_request_duration_seconds_bucket{verb!="WATCH"}[5m]))

# API Server 错误率
sum(rate(apiserver_request_total{code=~"5.."}[5m])) / sum(rate(apiserver_request_total[5m])) * 100
```

### 5. ETCD 健康

```promql
# ETCD Leader 变化
changes(etcd_server_is_leader[1h])

# ETCD 数据库大小
etcd_mvcc_db_total_size_in_bytes

# ETCD 磁盘 fsync 延迟
histogram_quantile(0.99, rate(etcd_disk_wal_fsync_duration_seconds_bucket[5m]))
```

## 告警分析流程

1. 获取当前活跃告警列表
2. 按严重级别分组（critical > warning > info）
3. 对每个告警：
   - 查询相关指标趋势（最近 1h/6h/24h）
   - 检查关联的 Pod/Node 状态
   - 分析告警触发模式（首次 vs 频繁）
4. 输出告警摘要和建议处置方案

## 容量规划

```promql
# CPU 趋势预测 (7天线性回归)
predict_linear(node_cpu_seconds_total{mode="idle"}[7d], 30*24*3600)

# 磁盘使用趋势预测
predict_linear(node_filesystem_avail_bytes[7d], 30*24*3600)
```
