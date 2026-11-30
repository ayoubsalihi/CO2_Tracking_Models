"""Serialize complete batches and summarize their metrics."""

import json
from pathlib import Path
from statistics import mean


def summarize(rows: list[dict], batch_seconds: float) -> dict:
    count = len(rows)
    output_tokens = sum(row["ollama"].get("eval_count", 0) for row in rows)
    eval_ns = sum(row["ollama"].get("eval_duration", 0) for row in rows)
    return {
        "question_count": count,
        "accuracy": sum(row["score"]["correct"] for row in rows) / count,
        "invalid_answer_rate": sum(row["score"]["invalid"] for row in rows) / count,
        "batch_duration_seconds": batch_seconds,
        "mean_latency_seconds": mean(row["latency_seconds"] for row in rows),
        "input_tokens": sum(row["ollama"].get("prompt_eval_count", 0) for row in rows),
        "output_tokens": output_tokens,
        "output_tokens_per_second": output_tokens * 1e9 / eval_ns if eval_ns else None,
    }


def save_batch(directory: Path, metadata: dict, responses: list[dict]) -> None:
    (directory / "run.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with (directory / "responses.jsonl").open("w", encoding="utf-8") as output:
        for response in responses:
            output.write(json.dumps(response, ensure_ascii=False) + "\n")
