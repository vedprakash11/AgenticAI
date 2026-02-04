"""
Lightweight in-process metrics for tool invocations and latency.
Enables observability without external dependencies.
"""

from __future__ import annotations

import logging
import time
from collections import defaultdict
from typing import Any

logger = logging.getLogger(__name__)

# In-memory counters and latency samples (tool_name -> count or list of ms)
_tool_counts: dict[str, int] = defaultdict(int)
_tool_latency_ms: dict[str, list[float]] = defaultdict(list)
_max_latency_samples_per_tool = 100


def record_tool_call(tool_name: str, elapsed_ms: float) -> None:
    """Record one tool invocation and its duration. Call from tools after execution."""
    _tool_counts[tool_name] += 1
    samples = _tool_latency_ms[tool_name]
    samples.append(elapsed_ms)
    if len(samples) > _max_latency_samples_per_tool:
        samples.pop(0)


def get_metrics() -> dict[str, Any]:
    """
    Return current metrics snapshot: tool call counts and latency stats.
    Safe to call from any thread.
    """
    counts = dict(_tool_counts)
    latency: dict[str, dict[str, float]] = {}
    for name, samples in list(_tool_latency_ms.items()):
        if samples:
            latency[name] = {
                "avg_ms": round(sum(samples) / len(samples), 2),
                "last_ms": round(samples[-1], 2),
                "count": len(samples),
            }
    return {"tool_counts": counts, "tool_latency": latency}


def log_metrics_summary() -> None:
    """Log a short summary of metrics (e.g. on shutdown or periodically)."""
    m = get_metrics()
    if not m["tool_counts"]:
        return
    logger.info(
        "metrics summary: tool_counts=%s latency=%s",
        dict(m["tool_counts"]),
        m["tool_latency"],
    )


def reset_metrics() -> None:
    """Clear all metrics. Useful for tests."""
    _tool_counts.clear()
    _tool_latency_ms.clear()
