---
name: infra-deploy-guide
description: |
  基础设施部署指南。用于 Kubernetes 集群初始化、ArgoCD 部署、VictoriaMetrics 监控栈部署、
  VictoriaLogs 日志栈部署、kube-prometheus-stack 指标采集部署。
  触发场景：集群初始化、基础设施部署、监控系统搭建、日志系统搭建、ArgoCD GitOps 配置。
allowed-tools: helm_deploy helm_status kubectl_get kubectl_apply create_namespace update_helm_values create_argocd_app_manifest git_commit_and_push
---

# 基础设施部署指南

## 集群初始化部署流程

### 前置条件检查
1. 确认目标集群 kubeconfig 可达
2. 确认 Helm 仓库已配置
3. 确认 GitOps 仓库可访问

### 部署顺序（依赖关系）

```
1. ArgoCD          → 基础，其他组件通过 ArgoCD GitOps 部署
2. VictoriaMetrics → 指标存储后端
3. kube-prometheus-stack → 指标采集（remote_write 到 VM）
4. VictoriaLogs    → 日志存储后端
```

### Step 1: 部署 ArgoCD

```bash
# 创建命名空间
kubectl create namespace argocd

# 使用 Helm 部署
helm install argocd argo/argo-cd \
  --namespace argocd \
  -f charts/argocd/values.yaml
```

关键配置项（charts/argocd/values.yaml）：
- `server.ingress.enabled`: 是否启用 Ingress
- `server.ingress.hosts`: 访问域名
- `configs.repositories`: Git 仓库配置

验证：
- ArgoCD Server Pod Running
- ArgoCD Repo Server Pod Running
- 能够通过 UI/CLI 登录

### Step 2: 部署 VictoriaMetrics

```bash
helm install victoria-metrics vm/victoria-metrics-k8s-stack \
  --namespace monitoring --create-namespace \
  -f charts/victoria-metrics-stack/values.yaml
```

关键配置项：
- `vmsingle.spec.retentionPeriod`: 数据保留周期（默认 30d）
- `vmsingle.spec.storage.storageClassName`: 存储类
- `vmsingle.spec.storage.resources.requests.storage`: 存储大小

验证：
- VMSingle/VMCluster Pod Running
- VMAlert Pod Running（如启用）
- 能够通过 API 查询指标

### Step 3: 部署 kube-prometheus-stack

```bash
helm install kps prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  -f charts/kube-prometheus-stack/values.yaml
```

关键配置：
- `prometheus.prometheusSpec.remoteWrite`: 配置 remote_write 到 VictoriaMetrics
- 禁用 Grafana（使用独立部署或 VM 自带）
- 禁用 AlertManager（使用 VMAlert）

验证：
- Prometheus Pod Running
- node-exporter DaemonSet Running
- kube-state-metrics Running
- remote_write 目标可达

### Step 4: 部署 VictoriaLogs

```bash
helm install victoria-logs vm/victoria-logs-single \
  --namespace logging --create-namespace \
  -f charts/victoria-logs/values.yaml
```

关键配置：
- `server.retentionPeriod`: 日志保留周期
- `server.persistentVolume.size`: 存储大小
- 日志采集器（fluent-bit/vector）配置

验证：
- VictoriaLogs Pod Running
- 日志采集器 DaemonSet Running
- 能够通过 LogsQL 查询日志

## 部署后验证清单

| 组件 | 检查项 | 方法 |
|------|--------|------|
| ArgoCD | Server 运行 | `kubectl get pods -n argocd` |
| ArgoCD | UI 可访问 | 浏览器访问 Ingress 地址 |
| VictoriaMetrics | VMSingle 运行 | `kubectl get pods -n monitoring -l app=vmsingle` |
| VictoriaMetrics | 指标写入 | PromQL: `up` |
| KPS | Prometheus 运行 | `kubectl get pods -n monitoring -l app.kubernetes.io/name=prometheus` |
| KPS | remote_write 正常 | Prometheus targets 页面 |
| VictoriaLogs | Server 运行 | `kubectl get pods -n logging` |
| VictoriaLogs | 日志写入 | LogsQL: `*` |

## 故障排查

### ArgoCD 部署失败
- 检查 PVC 是否绑定（需要 StorageClass）
- 检查 Ingress Controller 是否存在
- 检查 Git 仓库连接（SSH key / token）

### VictoriaMetrics 部署失败
- 检查存储配额是否充足
- 检查 CRD 是否安装（vm-operator）

### remote_write 不工作
- 检查 VictoriaMetrics 端点地址
- 检查网络策略是否允许跨 namespace 通信
- 检查认证配置
