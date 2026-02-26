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
  { id: "monitor-agent", name: "MonitorAgent", role: "Monitoring specialist", status: "online" },
  { id: "maintenance-agent", name: "MaintenanceAgent", role: "Ops diagnostics specialist", status: "online" },
  { id: "logging-agent", name: "LoggingAgent", role: "Logging specialist", status: "online" },
  { id: "infra-deploy-agent", name: "InfraDeployAgent", role: "Infrastructure deployment engineer", status: "online" },
  { id: "middleware-agent", name: "MiddlewareAgent", role: "Middleware ops engineer", status: "online" },
];

export const TEAMS = [
  { id: "ops-team", name: "Ops Team", description: "Routes to the right ops specialist" },
  { id: "infra-team", name: "Infra Team", description: "Coordinates infrastructure deployment and changes" },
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
