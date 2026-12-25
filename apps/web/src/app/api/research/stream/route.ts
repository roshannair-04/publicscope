import { NextResponse } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(request: Request) {
  let body: unknown;
  try { body = await request.json(); } catch {
    return NextResponse.json({ detail: "Invalid JSON request." }, { status: 400 });
  }
  const query = typeof body === "object" && body !== null && "query" in body && typeof body.query === "string" ? body.query.trim() : "";
  const mode = typeof body === "object" && body !== null && "mode" in body ? body.mode : "deep";
  if (query.length < 5 || query.length > 500 || (mode !== "quick" && mode !== "deep")) {
    return NextResponse.json({ detail: "Invalid research question or mode." }, { status: 422 });
  }
  try {
    const upstream = await fetch(new URL("/v1/agent/report/stream", process.env.PUBLICSCOPE_API_BASE_URL ?? "http://127.0.0.1:8000"), {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, mode }), cache: "no-store",
      signal: AbortSignal.any([request.signal, AbortSignal.timeout(900_000)]),
    });
    if (!upstream.ok || !upstream.body || !upstream.headers.get("content-type")?.includes("application/x-ndjson")) {
      return NextResponse.json({ detail: "Research stream unavailable. Check the Day 4 backend update." }, { status: 502 });
    }
    return new Response(upstream.body, { headers: { "Content-Type": "application/x-ndjson; charset=utf-8", "Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no" } });
  } catch {
    return NextResponse.json({ detail: "Cannot connect to the local research engine. Check FastAPI and Ollama." }, { status: 502 });
  }
}
