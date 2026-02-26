# Deploy MCP Server

Kubernetes deployment MCP Server providing Helm and kubectl operations via the MCP protocol for K8s cluster deployment and management.

## Features

### Helm Tools

- `helm_install` - Install a Helm chart
- `helm_upgrade` - Upgrade a Helm release
- `helm_rollback` - Rollback a Helm release
- `helm_uninstall` - Uninstall a Helm release
- `helm_list` - List Helm releases
- `helm_status` - Query release status
- `helm_history` - Release version history
- `helm_get_values` - Get current values
- `helm_repo_add` - Add a Helm repository
- `helm_repo_update` - Update repository index
- `helm_search` - Search charts

### Kubectl Tools

- `kubectl_get` - Query resources
- `kubectl_describe` - Describe resources
- `kubectl_apply` - Apply YAML manifests
- `kubectl_delete` - Delete resources
- `kubectl_logs` - Get pod logs
- `kubectl_exec` - Execute commands in pods
- `create_namespace` - Create namespaces
- `manage_configmap` - Manage ConfigMaps
- `manage_secret` - Manage Secrets
- `kubectl_scale` - Scale Deployment/StatefulSet

## Installation

```bash
cd mcp-servers/deploy-mcp
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Or with uv:

```bash
uv sync
```

## Running

```bash
# From project root
python server.py

# Or with venv
.venv/bin/python server.py
```

Defaults to SSE transport, listening on `http://127.0.0.1:8000`.

## Configuration

- **KUBECONFIG**: Specify kubeconfig path via environment variable
- **context**: Each tool supports a `context` parameter for multi-cluster scenarios

## Requirements

- Python >= 3.10
- `helm` and `kubectl` installed and in PATH
