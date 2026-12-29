# Green Local LLM Benchmark

How much energy does a local language model use to answer a fixed set of questions? This project runs `gemma4:12b` through Ollama, scores its multiple-choice answers and estimates energy use with CodeCarbon. The runner times each request and measures energy across the entire batch.

[Technical guide](docs/benchmark.md) · [Configuration](config/experiments.yaml) · [Verify a run](docs/benchmark.md#verify-a-run)

## Project status

| Work | Status |
|---|---|
| Local inference, scoring code and energy tracking | Implemented |
| Ten-question smoke test and measured pilot | Completed |
| Expanded benchmark | Two measured 30-question batches saved locally. The controlled three-repeat study remains open. |
| Scoring and result validation | Pending team review |
| [Analysis](notebooks/analytics.ipynb) and [visualization](figures/) | **Work in progress** |

The notebook reads a local run. The repository excludes raw run folders. You can run and verify the benchmark independently of the notebook.

## How it works

```mermaid
flowchart LR
    A[Validate inputs] --> B[Load and warm up]
    B --> C[Start tracker]
    C --> D[Query Ollama sequentially]
    D --> E[Stop tracker]
    E --> F[Score and save]
    F -.-> G[Analysis and visualization in progress]
```

The smoke test skips the tracker. The measured runs include host activity during inference. Loading, warm-up and scoring are timed or performed separately.

## Run the Windows pilot

Install Python 3.10+ and Ollama. From the repository root in PowerShell, create a fresh environment and install the benchmark dependencies.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Start Ollama. If it is already running, use that instance. Run the remaining commands from a separate PowerShell window.

```powershell
ollama serve
```

If `ollama list` already shows `gemma4:12b`, skip the pull and run the smoke test directly.

```powershell
ollama pull gemma4:12b
.\.venv\Scripts\python.exe -m scripts.run_experiments --dataset data/questions.jsonl --no-energy --repetitions 1
```

For the measured ten-question pilot, use the following command if the computer is in Morocco. Otherwise replace `MAR` with the three-letter ISO 3166-1 code for the computer's location.

```powershell
.\.venv\Scripts\python.exe -m scripts.run_experiments --dataset data/questions.jsonl --country MAR --repetitions 1
```

For the 30-question measured benchmark, replace `YOUR_COUNTRY_CODE` with the same location code. The example runs one batch. Omit `--repetitions 1` to run three batches.

```powershell
.\.venv\Scripts\python.exe -m scripts.run_experiments --country YOUR_COUNTRY_CODE --repetitions 1
```

Each completed batch writes `run.json`, `responses.jsonl`, and, when tracking is enabled, `emissions.csv` under `results/raw/<run-id>/`. Review CodeCarbon's startup logs to identify the measurement method before interpreting the energy estimates. The config defaults to three runs of the same Gemma batch. Run one benchmark at a time on the test machine.

## Scope and limits

The pilot machine has an Intel Core i7-8650U, 32 GB RAM and Intel UHD Graphics 620. The configuration requests CPU inference with four threads. A tracking check detected Windows Energy Meter Interface (RAPL) for the CPU and a RAM estimation model. Check the logs for each experiment.

The 30-question dataset includes the ten pilot questions. Repeating it helps measure variability on this machine. The small sample limits what we can infer about general model quality. The estimates cover inference only and exclude training and model downloads.

## Repository guide

| Path | Contents |
|---|---|
| [scripts/run_experiments.py](scripts/run_experiments.py) | Command-line options and configuration overrides |
| [src/](src/) | Ollama client, experiment runner, tracking, scoring and output writers |
| [data/](data/) | Pilot and expanded question sets with answer keys |
| [models/](models/) | Model setup notes |
| [results/raw/](results/raw/) | Local output folders, excluded from Git |
| [results/summaries/](results/summaries/) and [figures/](figures/) | Planned analysis outputs |

## Team responsibilities

| Owner | Responsibilities |
|---|---|
| Ayoub Salihi · benchmark engineering | Local Ollama setup, experiment runner, energy tracking, execution and implementation documentation |
| Partner · evaluation lead | Dataset verification, scoring specification, validation, methodology and poster draft. Analysis and visualization are in progress. |
| Both | Experiment design, integration, interpretation, limitations, final presentation |

See the [handoff checklist](docs/benchmark.md#handoff-for-analysis-and-visualization) before sharing run folders.

## Academic scope

Project 49 originally proposed comparing training energy for classical and deep learning models. The revised scope covers local LLM inference. Teacher approval of the change remains on the project checklist.
