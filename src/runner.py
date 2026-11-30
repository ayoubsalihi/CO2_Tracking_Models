"""Orchestrate complete inference batches and save one directory per run."""

import logging
import platform
import random
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import uuid4

from .evaluation import load_questions, score_answer
from .model_client import OllamaClient
from .results import save_batch, summarize
from .tracking import create_tracker, energy_metrics, track_batch


def run_experiments(config: dict, root: Path) -> None:
    dataset = root / config["dataset"]
    questions, dataset_digest = load_questions(dataset)
    output = root / config["output"]
    runtime = config["runtime"]
    client = OllamaClient(runtime["endpoint"], runtime["timeout_seconds"])
    runtime_version = client.request("/api/version")["version"]
    installed = {
        model["name"]: model for model in client.request("/api/tags")["models"]
    }
    models = config["models"].copy()
    identities = {}
    for model in models:
        tag = model["tag"]
        if tag not in installed:
            raise ValueError(f"Model {tag} is missing. Run: ollama pull {tag}")
        identity = installed[tag]
        actual_quantization = identity["details"]["quantization_level"]
        if actual_quantization != model["quantization"]:
            raise ValueError(f"{tag} has unexpected quantization {actual_quantization}.")
        model_info = client.request("/api/show", {"model": tag})
        identities[tag] = {
            **identity,
            "template": model_info.get("template"),
            "parameters": model_info.get("parameters"),
        }
    if len({item["digest"] for item in identities.values()}) != len(models):
        raise ValueError("Each configured tag must identify a distinct Ollama model digest.")

    tracking = config["tracking"]
    environment = {
        "platform": platform.platform(),
        "processor": platform.processor(),
        "python": platform.python_version(),
        "ollama": runtime_version,
        "codecarbon": version("codecarbon") if tracking["enabled"] else None,
    }
    output.mkdir(parents=True, exist_ok=True)
    random.Random(config["order_seed"]).shuffle(models)
    for repeat in range(1, config["repetitions"] + 1):
        offset = (repeat - 1) % len(models)
        for position, model in enumerate(models[offset:] + models[:offset], 1):
            tag = model["tag"]
            print(f"Run {repeat}/{config['repetitions']}, position {position}: {tag}", flush=True)
            metadata = {
                "repetition": repeat,
                "position": position,
                "dataset": config["dataset"],
                "dataset_sha256": dataset_digest,
                "environment": environment,
                "model": model,
                "ollama_model": identities[tag],
                "configuration": config,
            }
            result = run_batch(client, questions, metadata, output)
            print(f"Saved {result}", flush=True)


def run_batch(client: OllamaClient, questions: list[dict], metadata: dict, output: Path) -> Path:
    config = metadata["configuration"]
    settings = config["runtime"]
    tracking = config["tracking"]
    tag = metadata["model"]["tag"]
    timestamp = datetime.now(timezone.utc)
    run_id = f"{timestamp:%Y%m%dT%H%M%SZ}-{uuid4().hex[:12]}"
    destination = output / run_id
    try:
        with TemporaryDirectory(dir=output, prefix=".pending-") as work:
            directory = Path(work)
            tracker = create_tracker(tracking, directory)
            hardware = tracker.get_detected_hardware() if tracker is not None else None
            load_started = perf_counter()
            loaded = client.set_residency(tag, settings["keep_alive"], settings["options"])
            load_seconds = perf_counter() - load_started
            _, warmup_seconds = client.chat(
                tag, config["instructions"], config["warmup_question"], settings
            )
            with track_batch(tracker):
                started_at = datetime.now(timezone.utc)
                started = perf_counter()
                replies = [
                    client.chat(tag, config["instructions"], item["question"], settings)
                    for item in questions
                ]
                batch_seconds = perf_counter() - started

            rows = []
            for question, (reply, latency) in zip(questions, replies, strict=True):
                rows.append({
                    "question_id": question["id"],
                    "latency_seconds": latency,
                    "ollama": reply,
                    "score": score_answer(reply["message"]["content"], question["answer"]),
                })
            save_batch(directory, {
                **metadata,
                "run_id": run_id,
                "batch_started_at_utc": started_at.isoformat(),
                "codecarbon_hardware": hardware,
                "load_request_seconds": load_seconds,
                "ollama_load_duration_ns": loaded.get("load_duration"),
                "warmup_seconds": warmup_seconds,
                "metrics": summarize(rows, batch_seconds),
                "energy": energy_metrics(tracker, len(rows)),
            }, rows)
            directory.rename(destination)
    except BaseException:
        try:
            client.set_residency(tag, 0, settings["options"])
        except Exception:
            logging.exception("Could not unload %s after the run failed.", tag)
        raise
    client.set_residency(tag, 0, settings["options"])
    return destination
