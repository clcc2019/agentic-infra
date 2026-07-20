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
  { id: "codex", name: "Codex", role: "CLI + Skills infrastructure operator", status: "online" },
];
