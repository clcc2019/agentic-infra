---
name: middleware-ops
description: |
  中间件部署与运维技能。用于 Redis、MySQL、Kafka、PostgreSQL 等中间件的 Helm 部署、
  状态监控、性能调优、故障排查。
  触发场景：中间件部署、Redis 运维、MySQL 运维、Kafka 运维、数据库状态、缓存问题。
allowed-tools: helm_deploy helm_upgrade helm_status helm_get_values kubectl_get kubectl_describe get_database_status query_prometheus_metric
---

# 中间件部署与运维指南

## Redis 部署

### Helm 部署
```bash
helm install redis bitnami/redis \
  --namespace middleware --create-namespace \
  -f charts/middlewares/redis/values.yaml
```

### 关键配置
| 参数 | 说明 | 默认值 |
|------|------|--------|
| architecture | standalone/replication | replication |
| auth.password | 认证密码 | 随机生成 |
| master.persistence.size | 主节点存储 | 8Gi |
| replica.replicaCount | 副本数 | 3 |
| master.resources.limits.memory | 内存限制 | 256Mi |

### 健康检查 PromQL
```promql
# Redis 连接数
redis_connected_clients

# Redis 内存使用
redis_memory_used_bytes / redis_memory_max_bytes * 100

# Redis 命中率
rate(redis_keyspace_hits_total[5m]) / (rate(redis_keyspace_hits_total[5m]) + rate(redis_keyspace_misses_total[5m])) * 100

# Redis 慢查询
redis_slowlog_length
```

## MySQL 部署

### Helm 部署
```bash
helm install mysql bitnami/mysql \
  --namespace middleware \
  -f charts/middlewares/mysql/values.yaml
```

### 关键配置
| 参数 | 说明 | 默认值 |
|------|------|--------|
| architecture | standalone/replication | standalone |
| auth.rootPassword | root 密码 | 随机生成 |
| primary.persistence.size | 主节点存储 | 20Gi |
| primary.resources.limits.memory | 内存限制 | 512Mi |

### 健康检查 PromQL
```promql
# 连接数使用率
mysql_global_status_threads_connected / mysql_global_variables_max_connections * 100

# QPS
rate(mysql_global_status_queries[5m])

# 慢查询数
rate(mysql_global_status_slow_queries[5m])

# 锁等待
mysql_global_status_innodb_row_lock_waits
```

## Kafka 部署

### Helm 部署
```bash
helm install kafka bitnami/kafka \
  --namespace middleware \
  -f charts/middlewares/kafka/values.yaml
```

### 关键配置
| 参数 | 说明 | 默认值 |
|------|------|--------|
| replicaCount | Broker 数 | 3 |
| persistence.size | 存储大小 | 50Gi |
| kraft.enabled | 使用 KRaft 模式 | true |
| resources.limits.memory | 内存限制 | 1Gi |

### 健康检查 PromQL
```promql
# Consumer Lag
kafka_consumergroup_lag_sum

# Broker 活跃数
count(kafka_server_brokertopicmetrics_messagesin_total)

# Topic 消息速率
sum(rate(kafka_server_brokertopicmetrics_messagesin_total[5m])) by (topic)
```

## 中间件通用运维

### 部署后验证清单
1. Pod 全部 Running 且 Ready
2. Service 和 Endpoint 正确
3. PVC 绑定且容量正确
4. 连接测试通过（内部 + 外部）
5. 监控指标上报正常
6. 备份策略配置（如适用）

### 扩缩容操作
- 扩容前检查节点资源余量
- 有状态服务扩容需要确认存储类支持
- 缩容前确认数据已迁移/备份
- 所有扩缩容操作需要用户确认

### 故障排查流程
1. 检查 Pod 状态和事件
2. 检查资源使用率（CPU/内存/磁盘）
3. 查询最近日志中的错误
4. 检查连接数是否达到上限
5. 检查存储是否已满
6. 检查网络策略是否阻断
