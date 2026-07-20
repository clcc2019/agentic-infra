export type RunMode = "plan" | "apply";

export interface RunRequest {
  message: string;
  session_id?: string;
  stream: true;
  mode: RunMode;
  approved: boolean;
}

export interface RuntimeEvent {
  type?: string;
  content?: string;
  session_id?: string;
  [key: string]: unknown;
}

export interface StreamRunResult {
  sessionId?: string;
  eventCount: number;
}

export class RuntimeRequestError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "RuntimeRequestError";
  }
}

function errorDetail(payload: string): string {
  if (!payload) return "No response body";
  try {
    const parsed = JSON.parse(payload) as { detail?: unknown };
    if (typeof parsed.detail === "string") return parsed.detail;
  } catch {
    // The API may return plain text from an upstream proxy.
  }
  return payload.slice(0, 500);
}

export async function streamRun(
  request: RunRequest,
  onEvent: (event: RuntimeEvent) => void,
): Promise<StreamRunResult> {
  const response = await fetch("/api/runs", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    const detail = errorDetail(await response.text());
    throw new RuntimeRequestError(`Runtime request failed (${response.status}): ${detail}`);
  }
  if (!response.body) {
    throw new RuntimeRequestError("Runtime response did not include a stream body");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let dataLines: string[] = [];
  let sessionId: string | undefined;
  let eventCount = 0;
  let completed = false;

  const dispatch = () => {
    if (dataLines.length === 0) return;
    const data = dataLines.join("\n");
    dataLines = [];
    if (data === "[DONE]") {
      completed = true;
      return;
    }

    let event: RuntimeEvent;
    try {
      event = JSON.parse(data) as RuntimeEvent;
    } catch (cause) {
      throw new RuntimeRequestError(
        `Runtime sent invalid SSE JSON: ${cause instanceof Error ? cause.message : "parse failure"}`,
      );
    }
    if (!event || typeof event !== "object" || Array.isArray(event)) {
      throw new RuntimeRequestError("Runtime sent a non-object SSE event");
    }
    if (event.type === "error") {
      throw new RuntimeRequestError(
        typeof event.content === "string" ? event.content : "Codex runtime reported an error",
      );
    }
    if (typeof event.session_id === "string") sessionId = event.session_id;
    eventCount += 1;
    onEvent(event);
  };

  const consumeLine = (rawLine: string) => {
    const line = rawLine.endsWith("\r") ? rawLine.slice(0, -1) : rawLine;
    if (line === "") {
      dispatch();
      return;
    }
    if (line.startsWith("data:")) {
      const value = line.slice(5);
      dataLines.push(value.startsWith(" ") ? value.slice(1) : value);
    }
  };

  try {
    while (true) {
      const { done, value } = await reader.read();
      buffer += decoder.decode(value, { stream: !done });

      let newline = buffer.indexOf("\n");
      while (newline !== -1) {
        consumeLine(buffer.slice(0, newline));
        buffer = buffer.slice(newline + 1);
        newline = buffer.indexOf("\n");
      }

      if (done) break;
    }

    if (buffer) consumeLine(buffer);
    dispatch();
    if (!completed) {
      throw new RuntimeRequestError("Runtime stream ended before the completion marker");
    }
  } catch (error) {
    await reader.cancel().catch(() => undefined);
    throw error;
  } finally {
    reader.releaseLock();
  }
  return { sessionId, eventCount };
}
