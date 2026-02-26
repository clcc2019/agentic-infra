<div align="center">

# Agentic Infra

**AI-Powered Kubernetes Infrastructure Management Platform**

Built on [Agno](https://github.com/agno-agi/agno) · Pluggable MCP + Skills Architecture · K3s Native

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)](https://python.org)
[![K3s](https://img.shields.io/badge/K3s-Lightweight_K8s-FFC61C?logo=k3s&logoColor=white)](https://k3s.io)

[English](#overview) · [中文](#概述)

</div>

---

## Overview

Agentic Infra turns natural language into infrastructure operations. It uses LLM-powered agents to handle Kubernetes cluster deployment (Day 0/1) and intelligent operations (Day 2) — from bootstrapping a K3s cluster via SSH to diagnosing pod crashes through conversational AI.

### Key Features

- **K3s Auto-Deploy** — Provision lightweight Kubernetes clusters across bare-metal or VMs via SSH, no manual intervention
- **Pluggable MCP Servers** — 6 MCP servers (80+ tools) dynamically discovered and loaded from YAML config
- **Pluggable Skills** — Domain knowledge hot-loaded from filesystem, auto-matched to user queries
- **Multi-Agent Teams** — 5 specialized agents organized into 2 teams with routing and coordination
- **GitOps Native** — ArgoCD-driven deployments with human-approval gates
- **Full Observability** — VictoriaMetrics + kube-prometheus-stack + VictoriaLogs

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Web Portal                           │
│              Next.js + AG-UI Protocol                   │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────┐
│                 AgentOS Runtime                          │
│              Agno Framework + FastAPI                    │
│                                                         │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │  OpsTeam    │  │  InfraTeam   │  │   Workflows   │  │
│  │  (route)    │  │ (coordinate) │  │               │  │
│  │ ┌─────────┐ │  │ ┌──────────┐ │  │ Bootstrap     │  │
│  │ │Monitor  │ │  │ │InfraDeploy│ │  │ ComponentDeploy│ │
│  │ │Logging  │ │  │ │Middleware│ │  │               │  │
│  │ │Maintain │ │  │ │Monitor   │ │  │               │  │
│  │ └─────────┘ │  │ └──────────┘ │  └───────────────┘  │
│  └─────────────┘  └──────────────┘                      │
│         │                  │          ┌──────────────┐   │
│         │    Skills        │          │ PromptBuilder│   │
│         │  ┌──────────┐   │          └──────────────┘   │
│         │  │ k3s-ops  │   │                             │
│         │  │ k8s-diag │   │                             │
│         │  │ monitor  │   │                             │
│         │  │ logging  │   │                             │
│         │  │ infra    │   │                             │
│         │  │ middleware│  │                             │
│         │  └──────────┘   │                             │
└─────────┼─────────────────┼─────────────────────────────┘
          │                 │
┌─────────▼─────────────────▼─────────────────────────────┐
│                    MCP Servers                           │
│                                                         │
│  ┌────────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ │
│  │ linux-mcp  │ │ k8s-mcp  │ │argocd-mcp│ │deploy-mcp│ │
│  │  SSH ops   │ │apiserver │ │  GitOps   │ │Helm/kubectl││
│  └────────────┘ └──────────┘ └──────────┘ └──────────┘ │
│  ┌────────────┐ ┌──────────┐                            │
│  │ gitops-mcp │ │aianalysis│                            │
│  │ Git/manifests│ │Prometheus│                           │
│  └────────────┘ └──────────┘                            │
└─────────────────────────────────────────────────────────┘
```

## Project Structure

```
agentic-infra/
├── agent-os/                  # AgentOS core service
│   ├── agents/                # 5 specialized agents
│   ├── teams/                 # 2 team orchestrators (route + coordinate)
│   ├── workflows/             # Cluster bootstrap + component deploy
│   ├── tools/                 # MCPRegistry, AgentFactory, PromptBuilder
│   ├── skills/                # 6 pluggable skill packs
│   │   ├── k3s-ops/           #   K3s deploy & maintenance
│   │   ├── k8s-diagnostic/    #   K8s troubleshooting
│   │   ├── monitoring-ops/    #   VictoriaMetrics operations
│   │   ├── logging-ops/       #   VictoriaLogs operations
│   │   ├── infra-deploy-guide/#   Infrastructure deployment guide
│   │   └── middleware-ops/    #   Middleware operations
│   ├── prompts/               # Layered prompt builder
│   └── knowledge/             # Runbooks
├── mcp-servers/               # 6 MCP servers (80+ tools)
│   ├── linux-mcp/             #   SSH remote ops (19 tools)
│   ├── k8s-mcp/               #   K8s apiserver direct (14 tools)
│   ├── argocd-mcp/            #   ArgoCD management (11 tools)
│   ├── deploy-mcp/            #   Helm + kubectl (21 tools)
│   ├── gitops-mcp/            #   Git + manifest gen (14 tools)
│   └── aianalysis-mcp/        #   Observability queries
├── charts/                    # Helm values templates
├── portal/                    # Next.js web UI
└── deploy/                    # Docker Compose + K8s manifests
```

## Quick Start

### Prerequisites

- Python 3.12+
- Docker & Docker Compose
- At least one LLM API key (Anthropic or DeepSeek)

### Local Development

```bash
# Clone
git clone git@github.com:clcc2019/agentic-infra.git
cd agentic-infra

# Configure
cp .env.example .env
# Edit .env — set at least one LLM API key

# Launch full stack
cd deploy && docker-compose up -d

# Access
# Portal:      http://localhost:3000
# AgentOS API: http://localhost:8000/docs
```

### AgentOS Only (Dev Mode)

```bash
uv venv --python 3.12 && source .venv/bin/activate
uv pip install -e .
fastapi dev agent-os/app.py
```

## Agent Capabilities

| Agent | Model | Responsibility | MCP Tools |
|-------|-------|---------------|-----------|
| **MonitorAgent** | DeepSeek | Metrics queries, alert rules, dashboards | aianalysis-mcp |
| **LoggingAgent** | DeepSeek | Log search & analysis, collection config | aianalysis-mcp |
| **MaintenanceAgent** | Claude | Pod/node diagnostics, cluster health checks | aianalysis + k8s-mcp + linux-mcp |
| **InfraDeployAgent** | Claude | K3s deploy, infra bootstrap (ArgoCD/VM/VL) | linux + k8s + argocd + deploy + gitops |
| **MiddlewareAgent** | Claude | Middleware lifecycle (Redis/MySQL/Kafka) | argocd + deploy + gitops |

## MCP Servers

| Server | Port | Tools | Description |
|--------|------|-------|-------------|
| **linux-mcp** | 8085 | 19 | SSH remote execution, system info, service management, file ops |
| **k8s-mcp** | 8086 | 14 | K8s apiserver direct — Pod/Node/Resource CRUD, exec, logs |
| **argocd-mcp** | 8082 | 11 | ArgoCD app lifecycle, sync, rollback, repo management |
| **deploy-mcp** | 8083 | 21 | Helm install/upgrade/rollback, kubectl resource ops |
| **gitops-mcp** | 8084 | 14 | Git clone/commit/push, Helm values update, manifest gen |
| **aianalysis-mcp** | 8081 | — | Prometheus, VictoriaLogs, alerting, tracing |

### Pluggable MCP Config

All MCP servers are declared in `mcp_servers.yaml` — add new servers without touching agent code:

```yaml
servers:
  - name: my-custom-mcp
    url: http://localhost:9090/mcp
    description: My custom operations server
    enabled: true
    tags: [custom, ops]
    trigger_keywords: [custom, special]
```

Runtime management via Admin API:

```bash
# Register new MCP at runtime
curl -X POST http://localhost:8000/api/admin/mcp/register \
  -H 'Content-Type: application/json' \
  -d '{"name":"my-mcp","url":"http://localhost:9090/mcp"}'

# Check status
curl http://localhost:8000/api/admin/mcp/status
```

## Skills System

Skills are self-contained knowledge packs (Markdown + scripts + references) auto-discovered from filesystem:

```
skills/k3s-ops/
├── SKILL.md              # Instructions + trigger keywords
├── scripts/
│   ├── install_k3s_server.sh
│   ├── install_k3s_agent.sh
│   ├── k3s_health_check.sh
│   └── k3s_backup.sh
└── references/
    └── k3s_config_options.md
```

Progressive loading: **Discovery** (keyword match) → **Activation** (inject into prompt) → **Execution** (run scripts)

## Workflows

### ClusterBootstrap — Full cluster initialization

```
Validate Cluster → Deploy ArgoCD → Deploy Monitoring → Deploy Logging → Global Verify
                      ↑                  ↑                  ↑
                 Human Approval     Human Approval     Human Approval
```

### K3s Deployment — End-to-end via SSH

```
User: "Deploy K3s cluster on 3 servers"
  │
  ├─ linux_get_system_info  →  Pre-flight checks
  ├─ linux_upload_script    →  Upload install script
  ├─ linux_execute_command  →  Install K3s server
  ├─ linux_read_file        →  Read node token
  ├─ linux_execute_command  →  Join worker nodes
  └─ nodes_list + pods_list →  Verify cluster
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Agent Framework | [Agno](https://docs.agno.com) — AgentOS + Teams + Workflows |
| LLM | Claude (complex reasoning) + DeepSeek (lightweight queries) |
| Tool Protocol | [MCP](https://modelcontextprotocol.io) — Model Context Protocol |
| Frontend | Next.js + [AG-UI](https://docs.ag-ui.com) Protocol |
| K8s Distribution | [K3s](https://k3s.io) — Lightweight Kubernetes |
| IaC | Helm Charts + ArgoCD GitOps |
| Monitoring | VictoriaMetrics + kube-prometheus-stack |
| Logging | VictoriaLogs |

## License

[Apache License 2.0](LICENSE)

---

<div align="center">

# 中文文档

</div>

## 概述

Agentic Infra 将自然语言转化为基础设施操作。通过 LLM 驱动的 AI Agent，实现 Kubernetes 集群自动部署（Day 0/1）和智能运维（Day 2）—— 从通过 SSH 自动搭建 K3s 集群，到通过对话式 AI 诊断 Pod 故障。

### 核心特性

- **K3s 自动部署** — 通过 SSH 在裸金属或虚拟机上自动部署轻量级 Kubernetes 集群，无需人工干预
- **可插拔 MCP Server** — 6 个 MCP Server（80+ 工具），从 YAML 配置动态发现和加载
- **可插拔 Skills** — 领域知识从文件系统热加载，自动匹配用户查询
- **多 Agent 团队** — 5 个专业 Agent 组成 2 个团队，支持路由和协调模式
- **GitOps 原生** — ArgoCD 驱动的部署流程，内置人工审批关卡
- **全栈可观测** — VictoriaMetrics + kube-prometheus-stack + VictoriaLogs

## 快速开始

### 前置条件

- Python 3.12+
- Docker & Docker Compose
- 至少一个 LLM API Key（Anthropic 或 DeepSeek）

### 本地开发

```bash
# 克隆项目
git clone git@github.com:clcc2019/agentic-infra.git
cd agentic-infra

# 配置环境变量
cp .env.example .env
# 编辑 .env，至少填入一个 LLM API Key

# 启动全栈
cd deploy && docker-compose up -d

# 访问地址
# Portal:      http://localhost:3000
# AgentOS API: http://localhost:8000/docs
```

## Agent 能力矩阵

| Agent | 模型 | 职责 | MCP 工具 |
|-------|------|------|----------|
| **MonitorAgent** | DeepSeek | 指标查询、告警规则、Dashboard | aianalysis-mcp |
| **LoggingAgent** | DeepSeek | 日志查询分析、采集配置 | aianalysis-mcp |
| **MaintenanceAgent** | Claude | Pod/节点诊断、集群健康检查 | aianalysis + k8s-mcp + linux-mcp |
| **InfraDeployAgent** | Claude | K3s 部署、基础设施初始化 | linux + k8s + argocd + deploy + gitops |
| **MiddlewareAgent** | Claude | 中间件部署（Redis/MySQL/Kafka） | argocd + deploy + gitops |

## MCP Server 列表

| Server | 端口 | 工具数 | 说明 |
|--------|------|--------|------|
| **linux-mcp** | 8085 | 19 | SSH 远程执行、系统信息、服务管理、文件操作 |
| **k8s-mcp** | 8086 | 14 | K8s apiserver 直连 — Pod/Node/Resource CRUD、exec、logs |
| **argocd-mcp** | 8082 | 11 | ArgoCD 应用管理、同步、回滚 |
| **deploy-mcp** | 8083 | 21 | Helm 安装/升级/回滚、kubectl 资源操作 |
| **gitops-mcp** | 8084 | 14 | Git 操作 + Helm values 更新 + 清单生成 |
| **aianalysis-mcp** | 8081 | — | Prometheus 查询、日志分析、告警、链路追踪 |

### 可插拔 MCP 配置

所有 MCP Server 声明在 `mcp_servers.yaml` 中 —— 新增 Server 无需修改 Agent 代码：

```yaml
servers:
  - name: my-custom-mcp
    url: http://localhost:9090/mcp
    description: 自定义运维工具
    enabled: true
    tags: [custom, ops]
    trigger_keywords: [自定义, 运维]
```

支持运行时热插拔管理 API：

```bash
# 运行时注册新 MCP
curl -X POST http://localhost:8000/api/admin/mcp/register \
  -H 'Content-Type: application/json' \
  -d '{"name":"my-mcp","url":"http://localhost:9090/mcp"}'

# 查看状态
curl http://localhost:8000/api/admin/mcp/status
```

## Skills 系统

Skills 是自包含的知识包（Markdown + 脚本 + 参考文档），从文件系统自动发现：

```
skills/k3s-ops/
├── SKILL.md              # 指令 + 触发关键词
├── scripts/
│   ├── install_k3s_server.sh
│   ├── install_k3s_agent.sh
│   ├── k3s_health_check.sh
│   └── k3s_backup.sh
└── references/
    └── k3s_config_options.md
```

渐进式加载：**发现**（关键词匹配）→ **激活**（注入 Prompt）→ **执行**（运行脚本）

## 工作流

### ClusterBootstrap — 集群初始化

```
验证集群 → 部署 ArgoCD → 部署监控栈 → 部署日志栈 → 全局验证
               ↑              ↑             ↑
           人工审批        人工审批       人工审批
```

### K3s 部署 — 通过 SSH 端到端自动化

```
用户: "在 3 台服务器上部署 K3s 集群"
  │
  ├─ linux_get_system_info  →  前置检查
  ├─ linux_upload_script    →  上传安装脚本
  ├─ linux_execute_command  →  安装 K3s Server
  ├─ linux_read_file        →  读取 Node Token
  ├─ linux_execute_command  →  Worker 节点加入
  └─ nodes_list + pods_list →  验证集群状态
```

## 技术栈

| 层级 | 技术 |
|------|------|
| Agent 框架 | [Agno](https://docs.agno.com) — AgentOS + Teams + Workflows |
| 大模型 | Claude（复杂推理）+ DeepSeek（轻量查询） |
| 工具协议 | [MCP](https://modelcontextprotocol.io) — Model Context Protocol |
| 前端 | Next.js + [AG-UI](https://docs.ag-ui.com) Protocol |
| K8s 发行版 | [K3s](https://k3s.io) — 轻量级 Kubernetes |
| 基础设施即代码 | Helm Charts + ArgoCD GitOps |
| 监控 | VictoriaMetrics + kube-prometheus-stack |
| 日志 | VictoriaLogs |

## 许可证

[Apache License 2.0](LICENSE)
