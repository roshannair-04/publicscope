import { NextResponse } from "next/server";
import { parseLiveReport } from "@/lib/live-research";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

// The browser talks to this same-origin route. The backend stays local.
export async function POST(request: Request) {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ detail: "Invalid JSON request." }, { status: 400 });
  }
  const query = typeof body === "object" && body !== null && "query" in body && typeof body.query === "string"
    ? body.query.trim() : "";
  if (query.length < 5 || query.length > 500) {
    return NextResponse.json({ detail: "Enter a research question between 5 and 500 characters." }, { status: 422 });
  }
  const mode = typeof body === "object" && body !== null && "mode" in body ? body.mode : "deep";
  if (mode !== "quick" && mode !== "deep") return NextResponse.json({ detail: "Choose Quick or Deep research." }, { status: 422 });
  const base = process.env.PUBLICSCOPE_API_BASE_URL ?? "http://127.0.0.1:8000";
  try {
    const upstream = await fetch(new URL("/v1/agent/report", base), {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ query, mode }),
      cache: "no-store",
      signal: AbortSignal.any([request.signal, AbortSignal.timeout(900_000)]),
    });
    const data: unknown = await upstream.json();
    if (!upstream.ok) {
      const detail = typeof data === "object" && data !== null && "detail" in data &&
        typeof data.detail === "string" ? data.detail : "The research backend could not complete the request.";
      return NextResponse.json({ detail }, { status: upstream.status });
    }
    try {
      const report = parseLiveReport(data);
      if ((report.mode ?? "deep") !== mode) return NextResponse.json({ detail: "The backend does not support this research mode. Install the latest Day 4 update." }, { status: 502 });
      return NextResponse.json(report);
    } catch {
      return NextResponse.json({ detail: "The local backend returned an incompatible report. Check that the Day 3 claim fix is installed." }, { status: 502 });
    }
  } catch (error) {
    if (error instanceof Error && error.name === "TimeoutError") {
      return NextResponse.json({ detail: "The local research request timed out. Try a narrower question." }, { status: 504 });
    }
    return NextResponse.json({
      detail: "Could not complete the local research request. Confirm that FastAPI and Ollama are running.",
    }, { status: 502 });
  }
}
