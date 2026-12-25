"""Run a repeatable live report benchmark against the local API."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import httpx


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", default="How is Nvidia's dominance in AI chips being challenged?")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--mode", choices=["quick", "deep"], default="deep")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    print(f"Running {args.mode} research benchmark...", flush=True)
    started = perf_counter()
    try:
        response = httpx.post(
            args.base_url.rstrip("/") + "/v1/agent/report",
            json={"query": args.query, "mode": args.mode}, timeout=900.0,
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise SystemExit(f"Benchmark failed after {perf_counter() - started:.1f}s: {exc}") from exc
    body = response.json()
    performance = body.get("performance")
    if not performance:
        raise SystemExit("Performance data missing. Install the profiling patch and restart FastAPI.")
    stages = performance["stages_ms"]
    evaluation = stages.get("evaluation_including_claims", 0)
    claims = stages.get("claim_extraction", 0)
    summary = {
        "mode": body.get("mode", "deep"),
        "client_seconds": round(perf_counter() - started, 2),
        "backend_seconds": round(performance["total_ms"] / 1000, 2),
        "stage_seconds": {
            key: round(value / 1000, 2)
            for key, value in stages.items() if key != "evaluation_including_claims"
        } | {"coverage_evaluation": round(max(0, evaluation - claims) / 1000, 2)},
        "model_call_count": len(performance["model_calls"]),
        "model_calls": performance["model_calls"],
        "sources_found": len(body["sources"]),
        "articles_read": sum(s["content_status"] == "extracted" for s in body["sources"]),
        "article_cache_hits": body.get("article_cache_hits", 0),
        "claims": len(body["claims"]),
        "findings": len(body["report"]["findings"]),
        "sources_examined": body["sources_examined"],
        "rejected_claims": body["rejected_claims"],
        "claim_extraction_failures": body["claim_extraction_failures"],
        "duplicate_sources": body.get("duplicate_sources"),
        "omitted_sources": body.get("omitted_sources"),
        "irrelevant_sources": body.get("irrelevant_sources"),
        "rounds": len(body["rounds"]),
        "coverage": body["report"]["coverage"],
        "status": body["status"],
    }
    if args.output:
        args.output.write_text(json.dumps(body, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
