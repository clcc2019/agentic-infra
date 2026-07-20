# Agentic Infra

基于 Codex CLI、原生运维 CLI 与 Skills 的 Kubernetes 基础设施操作平台。

[English](README.md)

## 项目理念

Agentic Infra 不再实现一套 Agent 框架，也不把每个命令包装成远程 MCP 工具。Codex 本身就是 Agent Runtime：负责理解意图、读取技能、规划步骤、调用命令并汇总证据。

- **Codex 是唯一 Agent**：后端直接运行 `codex exec --json`，支持事件流和会话续接。
- **CLI 是统一执行面**：使用 `kubectl`、`helm`、`argocd`、`git`、`ssh`、`curl` 和技能脚本。
- **Skills 是领域能力层**：SKILL.md 保存流程和判断规则，`scripts/` 保存确定性操作，`references/` 按需加载。
- **变更边界在运行时**：默认 `plan` 只允许非变更操作；`apply` 必须显式提交 `approved=true`，且批准只覆盖请求中的明确范围。
- **MCP 仅为历史兼容**：旧实现保存在 `legacy/`，不进入默认依赖、镜像或启动链路。

## 架构

```text
Portal / API Client
        │  SSE / JSON
        ▼
FastAPI Runtime ── SkillRegistry
        │              │
        │              └─ skills/*/SKILL.md
        ▼
 codex exec --json
        │
        ├─ kubectl / helm / argocd
        ├─ git / ssh / curl
        └─ skills/*/scripts/*
```

## 内置技能

- `infra-deploy-guide`：ArgoCD、VictoriaMetrics、VictoriaLogs、kube-prometheus-stack
- `k3s-ops`：K3s 安装、扩容、升级、备份恢复与维护
- `k8s-diagnostic`：Pod、Node、调度、资源压力与探针故障诊断
- `monitoring-ops`：PromQL、告警、巡检与容量规划
- `logging-ops`：kubectl logs、LogsQL、VictoriaLogs 与采集链路
- `middleware-ops`：Redis、MySQL、Kafka、PostgreSQL 的 Helm 运维

每轮最多匹配 `MAX_MATCHED_SKILLS` 个技能。Codex 先完整读取匹配到的 SKILL.md，再按需读取 references 或运行 scripts。

## 快速开始

前置条件：Python 3.12+、[Codex CLI](https://developers.openai.com/codex/cli/)；按任务安装 kubectl、Helm、Argo CD CLI、ssh 等工具。

```bash
cp .env.example .env
uv sync --extra dev
codex login
uv run agentic-infra
```

打开：

- Portal：`http://localhost:3000`
- API 文档：`http://localhost:8000/docs`
- 健康检查：`http://localhost:8000/health`

启动前端：

```bash
cd portal
npm install
npm run dev
```

## API

非变更规划或诊断：

```bash
curl -N http://localhost:8000/api/runs \
  -H 'Content-Type: application/json' \
  -d '{"message":"检查当前集群 Pod 异常","stream":true}'
```

响应为 SSE，其中 `thread.started` 事件包含 `session_id`。后续请求传回该值即可续接 Codex 会话。

执行变更必须明确批准：

```bash
curl -N http://localhost:8000/api/runs \
  -H 'Content-Type: application/json' \
  -d '{
    "message":"按已审阅的 diff 升级 monitoring 命名空间中的 vm-stack",
    "mode":"apply",
    "approved":true,
    "stream":true
  }'
```

未提供 `approved=true` 的 apply 请求返回 HTTP 409。为允许 kubectl 等 CLI 访问集群网络，默认 plan 使用 `workspace-write` 沙箱并由运行时指令禁止变更；需要严格离线文件只读时设置 `CODEX_PLAN_SANDBOX=read-only`。运行时保留用户的 Codex 登录与 provider 配置，项目自身不注册 MCP，并明确要求 Codex 使用 CLI。

Portal 的集群初始化向导使用同样的两阶段流程：先以 `plan` 模式生成目标 context、diff 证据、执行步骤和回滚路径；只有用户审阅并勾选明确授权后，才会使用该计划的 `session_id` 续接 `apply`。配置一旦变化，旧计划和授权自动失效，必须重新规划。

## 创建技能

```text
skills/my-skill/
├── SKILL.md
├── scripts/       # 可选：确定性、重复或高风险流程
└── references/    # 可选：阈值、配置与详细资料
```

SKILL.md frontmatter 只包含：

```yaml
---
name: my-skill
description: 说明能力，以及哪些用户请求应触发此技能。
---
```

新增技能后调用 `POST /api/skills/reload`，无需重启服务。

## 容器部署

```bash
cd deploy
docker compose up --build
```

运行时镜像内置并校验 Codex、kubectl、Helm 和 Argo CD CLI。Compose 默认挂载工作区、`~/.codex`、`~/.kube` 和只读 `~/.ssh`。生产环境应改用专用服务账号、最小 RBAC、独立 Codex 凭据和受控工作区，避免挂载个人目录。

## 验证

```bash
uv run ruff check .
uv run pytest
cd portal && npm run typecheck && npm run build
```

## 迁移说明

旧 Agno 运行时代码已移除。原 MCP Server 与配置移至 `legacy/`，仅用于迁移参考，不受当前默认测试和部署支持。
