# Running and verifying the local LLM benchmark

[Project overview and installation](../Readme.md) · [Configuration](../config/experiments.yaml) · [Runner](../src/runner.py)

**Benchmark engineering** — Ayoub Salihi

**Analysis and visualization** — Halima Elmerzouki

One run is one pass through a question file with one model. The runner records a latency and score for each request. It estimates energy for the batch as a whole. A reader can verify a run without executing the analysis notebook.

## Choose a workload

Run these commands in PowerShell from the repository root after following the [Windows setup](../Readme.md#run-the-windows-pilot). Use `MAR` only for a machine in Morocco.

```powershell
$python = ".\.venv\Scripts\python.exe"
& $python -m scripts.run_experiments --help
& $python -m scripts.run_experiments --dataset data/questions.jsonl --no-energy --repetitions 1
```

The smoke test still calls the local model. It checks the full request and scoring path without starting CodeCarbon. For a measured pilot, replace `--no-energy` with `--country MAR`.

| Workload | File | Repetitions | Requests excluding warm-up |
|---|---|---:|---:|
| Smoke test or measured pilot | [10 questions](../data/questions.jsonl) | 1 | 10 |
| Single expanded batch | [30 questions](../data/benchmark_questions.jsonl) | 1 | 30 |
| Default study configuration | Same 30 questions | 3 | 90 |

The 30-question file includes the ten pilot questions. Repetitions measure variation on the same prompts. They do not increase the number of unique questions.

To run the three configured batches on a machine in Morocco, use the following command. Run one benchmark at a time.

```powershell
& $python -m scripts.run_experiments --country MAR
```

## What the runner does

1. [The CLI](../scripts/run_experiments.py) loads YAML and applies overrides. A relative `--config` path starts at the working directory. Relative dataset and output paths start at the project root. The repetition count must be a positive integer. Tracking requires a three-letter country code. The CLI checks its shape only.
2. [The loader](../src/evaluation.py) reads JSONL in file order, rejects missing or duplicate IDs, empty prompts and answer keys outside uppercase A–D, and records a SHA-256 digest of the file bytes. It does not check whether each key is factually correct.
3. [The client](../src/model_client.py) connects to Ollama over loopback HTTP. The runner reads the version, installed tags and model metadata. It checks quantization and rejects duplicate model digests in one configuration. For a thread-count comparison, run separate configurations with the same tag.
4. [The runner](../src/runner.py) loads the model, sends one warm-up request, then sends questions sequentially. Each chat contains the system instruction and one question. The answer key stays in the evaluator. With multiple models, a seeded shuffle and rotation change model order across repetitions. Question order stays fixed.
5. [The tracker](../src/tracking.py) wraps the request loop. After tracking stops, the runner scores replies, [writes the results](../src/results.py) in a temporary directory, renames it to the run ID and requests model unloading.

### Default runtime settings

| Setting | Value | Why record it |
|---|---|---|
| Model and quantization | `gemma4:12b`, `Q4_K_M` | Compare the recorded manifest digest too, since a tag can change. |
| Device and threads | `num_gpu=0`, `num_thread=4` | CPU-only execution is requested. Verify actual hardware use separately. |
| Generation | `temperature=0`, `seed=42`, `think=false` | Keep decoding settings fixed across batches. |
| Context and generation limits | 2,048 context tokens, 16 output tokens | Inspect termination reasons before attributing an invalid reply to model quality. |
| Runtime | `127.0.0.1:11434`, 180 s timeout, 30 min keep-alive | Keep the server local and record its version. |
| Tracking | Machine scope, 1 s sampling interval | Includes other activity on tracked components during inference. |

### Reproducing a batch

Record the Git revision with `git rev-parse HEAD`. Compare `dataset_sha256`, `ollama_model.digest`, the runtime options and the prompt instructions in each `run.json`. A change in line endings alone changes the dataset digest. Keep the laptop plugged in and use the same power mode. Record any interruptions.

The four-thread setting fixes CPU concurrency across runs. The short output limit suits single-letter answers but can truncate a longer reply. Inspect `ollama.done_reason` and the original reply when checking invalid answers. A fixed seed and zero temperature reduce variation without guaranteeing identical runtimes.

## Measurement boundaries

Loading and warm-up are timed separately. The batch timer starts just after tracking starts and stops before tracking ends. It includes sequential HTTP calls and local runtime overhead. Scoring, writing files and unloading happen outside the tracked interval.

CodeCarbon tracks the host because Ollama runs in a separate process. Its estimates depend on detected hardware and fallback methods. They are neither wall-socket readings nor isolated model power measurements. Record the CPU and RAM methods from startup logs, close unrelated workloads, keep the same power mode and report the electricity mix used for emissions estimates.

| Field | Interpretation |
|---|---|
| `metrics.accuracy` | Correct answers divided by all completed questions, including invalid replies in the denominator. |
| `metrics.invalid_answer_rate` | Fraction of replies that fail the format check. Surrounding whitespace, lowercase and one trailing period are accepted. `b.` is valid, while `Answer: B` is invalid even if B is correct. |
| `metrics.mean_latency_seconds` | Arithmetic mean of client request durations. |
| `metrics.output_tokens_per_second` | Total output tokens divided by summed Ollama evaluation time in seconds. Null if the summed duration is zero. This excludes prompt processing time. |
| `energy.energy_kwh_per_question` | Batch kWh divided by question count. Multiply by 1,000 for Wh per question. No individual prompt energy is measured. |
| `energy.estimated_emissions_g_co2e` | Estimated emissions for the whole batch, converted from kilograms to grams. |

The offline tracker uses the configured country to select an electricity carbon intensity. For a fixed intensity, estimated g CO2e equals batch kWh multiplied by g CO2e per kWh. The runner converts CodeCarbon’s returned kilograms to grams. Keep the country and tracking logs with the experiment.

### Example from the ten-question measured pilot

The first question asks for 2 + 2. The evaluator receives the key separately from the model. This excerpt from `responses.jsonl` omits runtime metadata and rounds latency to milliseconds.

```json
{
  "question_id": "q001",
  "latency_seconds": 9.967,
  "ollama": {"message": {"content": "B"}, "done_reason": "stop"},
  "score": {"expected": "B", "extracted": "B", "correct": true, "invalid": false}
}
```

The same run recorded 0.000924377 kWh across ten questions, or about 0.0924 Wh per question. That average applies to the batch. The individual row above has no energy field. These preliminary values illustrate the file format.

## Verify a run

Use the directory printed after **Saved**. The run ID combines a UTC timestamp taken before loading with a random 12-character hexadecimal suffix. The measured start time is stored separately in `batch_started_at_utc`. Under the default output path, each completed batch contains the following files.

| File | Contents |
|---|---|
| `run.json` | Run ID, repetition, position, UTC start, configuration, dataset digest, model identity, runtime versions, detected hardware, timings, metrics and energy. |
| `responses.jsonl` | One row per question with `question_id`, `latency_seconds`, the Ollama reply and `score` (expected, extracted, correct, invalid). |
| `emissions.csv` | CodeCarbon output for a tracked run. With tracking disabled, the JSON energy field is null. Never count missing energy as zero. |

Replace `RUN_ID` with a completed directory name. This check reads the files without changing them.

```powershell
$dir = "results/raw/RUN_ID"
$run = Get-Content -Raw -LiteralPath "$dir/run.json" | ConvertFrom-Json
$rows = @(Get-Content -LiteralPath "$dir/responses.jsonl" | ForEach-Object { $_ | ConvertFrom-Json })
if ($rows.Count -eq 0 -or $rows.Count -ne $run.metrics.question_count) { throw "Unexpected response count" }
if (@($rows.question_id | Sort-Object -Unique).Count -ne $rows.Count) { throw "Repeated question ID" }
$correct = @($rows | Where-Object { $_.score.correct }).Count
$invalid = @($rows | Where-Object { $_.score.invalid }).Count
if ([Math]::Abs($correct / $rows.Count - $run.metrics.accuracy) -gt 1e-9) { throw "Accuracy mismatch" }
if ([Math]::Abs($invalid / $rows.Count - $run.metrics.invalid_answer_rate) -gt 1e-9) { throw "Invalid rate mismatch" }
if ($run.configuration.tracking.enabled -and ($null -eq $run.energy -or !(Test-Path "$dir/emissions.csv"))) { throw "Missing tracking output" }
$run.metrics
$run.energy
```

## Handoff for analysis and visualization

**Work in progress.** The [notebook](../notebooks/analytics.ipynb) currently reads a specific local run. Git excludes raw batches. A fresh checkout does not include that run or the notebook's pandas and Matplotlib dependencies. The benchmark CLI runs independently of the notebook.

- Share reviewed run folders with the evaluation lead, retaining the original run IDs. Keep raw files unchanged and review machine identifiers and local paths before public release.
- Supply the Git revision, power settings and tracking logs alongside the folders. The runner does not automatically capture all three.
- Match each response to its question by ID within the exact dataset version. When joining across runs, use both run ID and question ID.
- Keep smoke tests separate from measured runs. Record any interrupted runs and rerun the whole batch if needed. The runner does not resume partial batches.
- Reserve [summaries](../results/summaries/) and [figures](../figures/) for validated analysis outputs. No comparative conclusions are claimed here.

## Troubleshooting

| Symptom | Check |
|---|---|
| Local connection fails | Start Ollama once and check that the configured host and port match the running server. |
| Model missing or quantization mismatch | Check `ollama list` and `ollama show gemma4:12b`. Resolve any mismatch before comparing runs. |
| Dataset rejected | Inspect the reported line for a duplicate ID, missing text or an invalid key. |
| Tracking returns no measurement | Inspect CodeCarbon logs and country settings. Use a smoke test to isolate inference issues, then repeat with tracking enabled. |
