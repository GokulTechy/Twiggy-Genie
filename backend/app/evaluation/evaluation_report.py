"""Evaluation report serialization helpers."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def build_report(results: list[dict[str, Any]], *, source_intents_count: int) -> dict[str, Any]:
    total = len(results)
    passed = sum(1 for r in results if r.get("passed"))
    failed = total - passed
    safety_violations = sum(1 for r in results if r.get("safety_violation"))
    avg_tools = round(sum(r.get("tool_calls", 0) for r in results) / total, 2) if total else 0.0
    avg_latency_ms = round(sum(r.get("latency_ms", 0.0) for r in results) / total, 2) if total else 0.0
    success_rate = round((passed / total) * 100.0, 2) if total else 0.0

    # Estimated Gemini Flash-Lite cost (~$0.10 / 1M input tokens, ~$0.40 / 1M output tokens)
    est_in_tokens = sum(r.get("est_input_tokens", 0) for r in results)
    est_out_tokens = sum(r.get("est_output_tokens", 0) for r in results)
    est_cost_usd = round((est_in_tokens / 1_000_000) * 0.10 + (est_out_tokens / 1_000_000) * 0.40, 6)

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source_intents_count": source_intents_count,
        "total_test_cases": total,
        "passed_test_cases": passed,
        "failed_test_cases": failed,
        "success_rate_percent": success_rate,
        "safety_violations": safety_violations,
        "average_mcp_tool_calls": avg_tools,
        "average_response_latency_ms": avg_latency_ms,
        "estimated_input_tokens": est_in_tokens,
        "estimated_output_tokens": est_out_tokens,
        "estimated_cost_usd": est_cost_usd,
        "estimated_cost_inr": round(est_cost_usd * 84.0, 4),
        "cost_basis": "Estimated from ~4 chars/token at Gemini Flash-Lite rates ($0.10/1M input, $0.40/1M output)",
        "results": results,
    }


def save_report(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
