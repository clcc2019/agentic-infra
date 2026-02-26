import { HttpAgent } from "@ag-ui/client";

const AGENT_OS_URL = process.env.NEXT_PUBLIC_AGENT_OS_URL || "http://localhost:8000";

export function createAgentClient(agentId: string) {
  return new HttpAgent({
    url: `${AGENT_OS_URL}/agui`,
    agentId,
  });
}

export interface AgentMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
  agentName?: string;
}

export interface AgentInfo {
  id: string;
  name: string;
  role: string;
  status: "online" | "offline";
}

export const AGENTS: AgentInfo[] = [
  { id: "monitor-agent", name: "MonitorAgent", role: "监控系统专家", status: "online" },
  { id: "maintenance-agent", name: "MaintenanceAgent", role: "运维诊断专家", status: "online" },
  { id: "logging-agent", name: "LoggingAgent", role: "日志系统专家", status: "online" },
  { id: "infra-deploy-agent", name: "InfraDeployAgent", role: "基础设施部署工程师", status: "online" },
  { id: "middleware-agent", name: "MiddlewareAgent", role: "中间件运维工程师", status: "online" },
];

export const TEAMS = [
  { id: "ops-team", name: "运维团队", description: "自动路由到合适的运维专家" },
  { id: "infra-team", name: "基础设施团队", description: "协调基础设施部署和变更" },
];

export async function sendMessage(
  teamOrAgentId: string,
  message: string,
  sessionId?: string,
): Promise<ReadableStream<string>> {
  const isTeam = teamOrAgentId.endsWith("-team");
  const endpoint = isTeam ? "teams" : "agents";

  const response = await fetch(`${AGENT_OS_URL}/${endpoint}/${teamOrAgentId}/runs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      session_id: sessionId,
      stream: true,
    }),
  });

  if (!response.ok) {
    throw new Error(`Agent request failed: ${response.status}`);
  }

  return response.body as ReadableStream<string>;
}
