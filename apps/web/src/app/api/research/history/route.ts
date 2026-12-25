import { NextResponse } from "next/server";
import { parseLiveReport } from "@/lib/live-research";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(request: Request) {
  const id = new URL(request.url).searchParams.get("id");
  if (id !== null && !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id)) {
    return NextResponse.json({ detail: "Invalid investigation ID." }, { status: 422 });
  }
  try {
    const response = await fetch(new URL(`/v1/investigations${id ? `/${id}` : ""}`, process.env.PUBLICSCOPE_API_BASE_URL ?? "http://127.0.0.1:8000"), {
      cache: "no-store", signal: AbortSignal.any([request.signal, AbortSignal.timeout(10000)]),
    });
    if (!response.ok) return NextResponse.json({ detail: "Local investigation history is unavailable." }, { status: response.status });
    const data = await response.json();
    return NextResponse.json(id ? parseLiveReport(data) : data);
  } catch {
    return NextResponse.json({ detail: "Could not load local investigation history." }, { status: 502 });
  }
}
