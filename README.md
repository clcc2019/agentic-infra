# Agentic Infra

基于 [Agno](https://github.com/agno-agi/agno) 框架构建的 AI 驱动 Kubernetes 基础设施管理平台。

通过自然语言与 AI Agent 交互，完成集群基础设施部署（Day 0/1）和智能运维（Day 2）。

## 架构

```
Web Portal (Next.js + AG-UI)
        │
AgentOS Runtime (Agno FastAPI)
  ├── OpsTeam (route)      ── MonitorAgent / LoggingAgent / MaintenanceAgent
  └── InfraTeam (coordinate) ── InfraDeployAgent / MiddlewareAgent
        │
MCP Servers
  ├── aianalysis-mcp   (已有，Prometheus/Logs/K8s 查询)
  ├── argocd-mcp       (ArgoCD Application CRUD/Sync/Rollback)
  ├── deploy-mcp       (Helm install/upgrade + kubectl 操作)
  └── gitops-mcp       (Git 操作 + Manifest 生成)
        │
Infrastructure
  ├── ArgoCD           (GitOps 引擎)
  ├── VictoriaMetrics  (指标存储)
  ├── kube-prometheus   (指标采集)
  ├── VictoriaLogs     (日志存储)
  └── Middlewares      (Redis / MySQL / Kafka)
```

## 项目结构

```
├── agent-os/            AgentOS 核心服务
│   ├── agents/          5 个专业 Agent
│   ├── teams/           2 个 Team 编排（route + coordinate）
│   ├── workflows/       集群初始化 + 组件部署工作流
│   ├── tools/           Helm / kubectl / Git 工具集
│   └── knowledge/       运维手册
├── mcp-servers/         3 个 MCP Server（46 个工具）
│   ├── argocd-mcp/      ArgoCD 操作（11 工具）
│   ├── deploy-mcp/      Helm + kubectl（21 工具）
│   └── gitops-mcp/      Git + Manifest（14 工具）
├── charts/              7 套 Helm Values 模板
├── portal/              Next.js Web Portal
└── deploy/              Docker Compose + K8s 部署清单
```

## 快速开始

### 前置条件

- Python 3.12+
- Node.js 22+
- Docker & Docker Compose
- kubectl + Helm 3（部署操作需要）

### 本地开发

```bash
# 1. 克隆项目
git clone git@github.com:clcc2019/agentic-infra.git
cd agentic-infra

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env，至少填入一个 LLM API Key

# 3. 启动全栈（PostgreSQL + AgentOS + MCP Servers + Portal）
cd deploy && docker-compose up -d

# 4. 访问
# Portal:       http://localhost:3000
# AgentOS API:  http://localhost:8000/docs
# AgentOS 配置: http://localhost:8000/config
```

### 仅启动 AgentOS（开发调试）

```bash
# 安装依赖
uv venv --python 3.12 && source .venv/bin/activate
uv pip install -e .

# 启动
fastapi dev agent-os/app.py
```

## Agent 能力矩阵

| Agent | 模型 | 职责 | MCP 工具 |
|-------|------|------|----------|
| MonitorAgent | DeepSeek | 指标查询、告警规则、Dashboard | aianalysis-mcp |
| LoggingAgent | DeepSeek | 日志查询分析、采集配置 | aianalysis-mcp |
| MaintenanceAgent | Claude | Pod/节点诊断、集群健康检查 | aianalysis-mcp |
| InfraDeployAgent | Claude | 基础设施部署（ArgoCD/VM/VL） | argocd + deploy + gitops |
| MiddlewareAgent | Claude | 中间件部署（Redis/MySQL/Kafka） | argocd + deploy + gitops |

## 工作流

### ClusterBootstrap - 集群初始化

```
验证集群 → 部署 ArgoCD → 部署监控栈 → 部署日志栈 → 全局验证
                ↑              ↑             ↑
            需人工确认      需人工确认    需人工确认
```

### ComponentDeploy - 组件部署（GitOps）

```
克隆仓库 → 更新 Values → 提交推送 → ArgoCD 同步 → 验证部署
                ↑                        ↑
            需人工确认              需人工确认
```

## 技术栈

- **Agent Framework**: [Agno](https://docs.agno.com) (AgentOS + Teams + Workflows)
- **LLM**: Claude (复杂推理) + DeepSeek (轻量查询)
- **MCP**: Model Context Protocol (工具标准化)
- **Frontend**: Next.js + [AG-UI](https://docs.ag-ui.com) Protocol
- **IaC**: Helm Charts + ArgoCD GitOps
- **Monitoring**: VictoriaMetrics + kube-prometheus-stack
- **Logging**: VictoriaLogs

## License

Apache License 2.0
