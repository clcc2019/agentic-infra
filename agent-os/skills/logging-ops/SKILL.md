---
name: logging-ops
description: |
  日志运维技能。用于 VictoriaLogs LogsQL 查询、Pod 日志分析、错误模式识别、日志系统运维。
  触发场景：日志查询、日志分析、VictoriaLogs 运维、错误排查、日志模式、fluent-bit 配置。
allowed-tools: query_pod_logs query_loki_logs analyze_tempo_trace
---

# 日志运维指南

## VictoriaLogs 查询语法 (LogsQL)

### 基础查询
```logsql
# 按命名空间查询
k8s_cluster:k8s-prod namespace:default

# 按 Pod 名称查询（支持正则）
k8s_cluster:k8s-prod pod:~"nginx.*"

# 关键词过滤
k8s_cluster:k8s-prod namespace:production error

# 精确短语匹配
k8s_cluster:k8s-prod "connection refused"

# 排除模式
k8s_cluster:k8s-prod error NOT "health check"
```

### 高级查询
```logsql
# 多条件组合
k8s_cluster:k8s-prod namespace:production container:app error OR exception

# 正则匹配日志内容
k8s_cluster:k8s-prod ~"OOM|OutOfMemory|killed process"

# 按容器过滤
k8s_cluster:k8s-prod pod:my-app container:sidecar
```

## 日志分析流程

### 1. 错误日志分析
1. 查询最近 1 小时的 error/exception 日志
2. 按错误类型分组统计
3. 识别错误模式（是否重复、是否集中在某个 Pod）
4. 关联 Pod 状态和事件
5. 给出根因分析和建议

### 2. 性能日志分析
1. 搜索 slow/timeout/latency 相关日志
2. 提取响应时间数据
3. 识别慢请求的共性（同一接口、同一数据库查询等）
4. 关联当时的资源使用率
5. 定位性能瓶颈

### 3. 应用启动日志分析
1. 查询 Pod 最近重启前后的日志
2. 搜索 panic/fatal/killed/OOM 关键词
3. 检查启动顺序和依赖服务连通性
4. 分析 readiness/liveness probe 失败日志

## 集群标签映射

| 集群名称 | k8s_cluster 标签值 |
|----------|-------------------|
| 生产集群 | k8s-prod |
| 计算集群 | k8s-hpc |
| 腾讯云集群 | tke-apcpa-prod |
| LLM 集群 | k8s-llm |
| 智能语音集群 | k8s-cce |
| 阿里云集群 | k8s-ack |

## 日志采集器运维

### fluent-bit 常见问题
- 内存溢出：检查 buffer 配置，限制 Mem_Buf_Limit
- 日志丢失：检查 backpressure，增加 Retry_Limit
- 解析失败：检查 Parser 配置是否匹配日志格式

### vector 常见问题
- 高 CPU：检查 transform 中是否有复杂正则
- 连接断开：检查 VictoriaLogs 端点可达性
- 数据延迟：检查 batch 和 buffer 配置
