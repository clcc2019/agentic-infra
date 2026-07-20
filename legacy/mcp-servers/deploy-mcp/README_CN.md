# Deploy MCP Server

Kubernetes 部署 MCP Server，通过 MCP 协议提供 Helm 和 kubectl 操作，用于 K8s 集群的部署与管理。

## 功能

### Helm 工具

- `helm_install` - 安装 Helm Chart
- `helm_upgrade` - 升级 Helm Release
- `helm_rollback` - 回滚 Helm Release
- `helm_uninstall` - 卸载 Helm Release
- `helm_list` - 列出 Helm Release
- `helm_status` - 查询 Release 状态
- `helm_history` - Release 版本历史
- `helm_get_values` - 获取当前 Values
- `helm_repo_add` - 添加 Helm 仓库
- `helm_repo_update` - 更新仓库索引
- `helm_search` - 搜索 Chart

### Kubectl 工具

- `kubectl_get` - 查询资源
- `kubectl_describe` - 描述资源详情
- `kubectl_apply` - 应用 YAML 清单
- `kubectl_delete` - 删除资源
- `kubectl_logs` - 获取 Pod 日志
- `kubectl_exec` - 在 Pod 中执行命令
- `create_namespace` - 创建命名空间
- `manage_configmap` - 管理 ConfigMap
- `manage_secret` - 管理 Secret
- `kubectl_scale` - 扩缩 Deployment/StatefulSet 副本数

## 安装

```bash
cd mcp-servers/deploy-mcp
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

或使用 uv：

```bash
uv sync
```

## 运行

```bash
# 从项目根目录
python server.py

# 或使用 venv
.venv/bin/python server.py
```

默认使用 SSE 传输协议，监听 `http://127.0.0.1:8000`。

## 配置

- **KUBECONFIG**：通过环境变量指定 kubeconfig 路径
- **context**：每个工具都支持 `context` 参数，用于多集群场景

## 环境要求

- Python >= 3.10
- `helm` 和 `kubectl` 已安装并在 PATH 中
