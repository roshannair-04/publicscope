import { parseLiveReport, type LiveResearchResult, type ResearchMode } from "./live-research";

export interface ResearchProgress {
  stage: string;
  message: string;
  round?: number;
  queries?: string[];
}

export async function consumeResearchStream(
  body: ReadableStream<Uint8Array>, mode: ResearchMode, onProgress: (event: ResearchProgress) => void,
): Promise<LiveResearchResult> {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  const consume = (line: string): LiveResearchResult | null => {
    if (!line.trim()) return null;
    const event: unknown = JSON.parse(line);
    if (typeof event !== "object" || event === null || !("type" in event)) throw new Error("Invalid research event.");
    if (event.type === "error") throw new Error("message" in event && typeof event.message === "string" ? event.message : "Research failed.");
    if (event.type === "progress" && "stage" in event && typeof event.stage === "string" && "message" in event && typeof event.message === "string") {
      onProgress({ stage: event.stage, message: event.message,
        round: "round" in event && typeof event.round === "number" ? event.round : undefined,
        queries: "queries" in event && Array.isArray(event.queries) && event.queries.every(q => typeof q === "string") ? event.queries : undefined });
    }
    if (event.type === "result" && "report" in event) {
      const result = parseLiveReport(event.report);
      if ((result.mode ?? "deep") !== mode) throw new Error("Research mode mismatch. Update the backend.");
      return result;
    }
    return null;
  };
  try {
    while (true) {
      const { done, value } = await reader.read();
      buffer += done ? decoder.decode() : decoder.decode(value, { stream: true });
      let newline: number;
      while ((newline = buffer.indexOf("\n")) >= 0) {
        const line = buffer.slice(0, newline);
        buffer = buffer.slice(newline + 1);
        const result = consume(line);
        if (result) return result;
      }
      if (done) {
        const result = consume(buffer);
        if (result) return result;
        throw new Error("Research stream ended before the report arrived. Try again.");
      }
    }
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}
