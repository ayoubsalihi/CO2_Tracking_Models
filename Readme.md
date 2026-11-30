# Green Local LLM Benchmark

A student research project measuring the answer quality, energy consumption, and speed of `gemma4:12b` running locally on one computer.

**Status:** the ten-question smoke test and measured pilot are complete. The default benchmark now uses 30 questions.

## Run the Windows pilot

From the project root, create a Python 3.10+ environment and install the dependencies.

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

For the 30-question measured benchmark, replace `YOUR_COUNTRY_CODE` with the three-letter ISO 3166-1 code for the machine's physical location. The example runs one batch. Omit `--repetitions 1` to run three batches.

```powershell
.\.venv\Scripts\python.exe -m scripts.run_experiments --country YOUR_COUNTRY_CODE --repetitions 1
```

Each completed batch writes `run.json`, `responses.jsonl`, and, when tracking is enabled, `emissions.csv` under `results/raw/<run-id>/`. Review CodeCarbon's startup logs to identify the measurement method before interpreting the energy estimates. The config defaults to three runs of the same Gemma batch. Run one benchmark at a time on the test machine.

## Project idea

How much energy and time does `gemma4:12b` need to answer a fixed set of questions on this laptop, and how accurate are its answers?

We will repeat the same question batch, estimate energy use and carbon emissions, and report the average and variability across runs.

## Scope

- Run `gemma4:12b` locally through Ollama.
- Benchmark CPU-only text inference.
- Produce a notebook, raw results, charts, and a poster.

**Academic alignment:** Project 49 originally covers training energy and a classical ML versus deep learning comparison. This proposal changes the scope to local LLM inference and requires agreement with the teacher. It does not reproduce the original training footprint of downloaded models.

## Test machine

| Component | Available hardware |
|---|---|
| Processor | Intel Core i7-8650U |
| Memory | 32 GB RAM |
| Storage | 512 GB SSD; free space to check |
| GPU | Intel(R) UHD Graphics 620 |
| Initial execution plan | CPU-only pilot, subject to hardware confirmation |

All benchmark runs use this machine. The ten-question pilot checks whether the model runs reliably and how long the batch takes.

A tracking smoke test detected Windows Energy Meter Interface (RAPL) for CPU energy and an estimation model for RAM. Confirm the method again in the measured pilot logs.

## Model configuration

The pilot uses Ollama's `gemma4:12b` tag at Q4_K_M. Thinking is disabled for the single-letter multiple-choice task. The runner checks the installed quantization and records the model manifest digest before measurement.

## Proposed technical stack

| Tool | Role |
|---|---|
| Python + virtual environment | Experiment automation |
| Ollama | Local model execution |
| Python HTTP client | Send requests to the local runtime |
| CodeCarbon | Estimate energy consumption and carbon emissions |
| pandas | Process and summarize results |
| Matplotlib / Seaborn | Create charts |
| Jupyter Notebook | Present analysis and methodology |
| JSONL / CSV | Store questions, responses, and measurements |
| YAML | Store experiment configuration |
| Git / GitHub | Version code, configuration, and documentation |

The pilot uses Ollama. Each run records the runtime version and the Ollama manifest digest for the selected model.

## Local architecture

```mermaid
flowchart TD
    subgraph PC["Test computer"]
        A["Questions and configuration"] --> B["Python experiment runner"]
        B --> C["Ollama with gemma4:12b"]
        C --> B
        B --> D["Responses and evaluation"]
        E["CodeCarbon machine tracking"] --> F["Energy measurements"]
        D --> G["Saved experiment results"]
        F --> G
        G --> H["Notebook and charts"]
    end
```

The runner sends prompts to Ollama over localhost HTTP.

The runner starts and stops tracking around the question batch. Because the model runtime is a separate process, tracking must cover its workload rather than only the Python client.

## Experimental protocol

1. Validate the dataset, configuration, model identity, and runtime.
2. Load Gemma and record loading separately.
3. Perform an excluded warm-up.
4. Start energy tracking.
5. Send the fixed question batch sequentially.
6. Wait for all responses, then stop tracking.
7. Score responses outside the measured interval.
8. Save raw outputs, measurements, and environment metadata.
9. Repeat the batch at least three times with the same settings.
10. Report averages and variability.

### Controls

- Same questions, question order, prompt instructions, and scoring rules.
- Fixed context limit, output-token cap, thread settings, and generation parameters.
- Record the chat template and reasoning mode.
- Keep the laptop plugged in with a consistent power mode.
- Close unrelated workloads and keep cooling conditions consistent.
- Distinguish model loading, warm-up, inference, and evaluation.
- Measure batches rather than claiming precise energy readings for short individual answers.

## Evaluation data

The default benchmark uses 30 original multiple-choice questions covering factual recall, arithmetic, and short reasoning. The first ten are also available as a standalone smoke test in `data/questions.jsonl`. Each results file records the dataset path and SHA-256 digest.

Each JSONL line contains one item:

```json
{"id":"q001","question":"What is 2 + 2? A) 3 B) 4 C) 5","answer":"B"}
```

The example illustrates the format only; it is not a sufficient benchmark. The answer key is used by the evaluator and must not be included in prompts.

The pilot accepts a single letter from A to D, case-insensitive, with an optional trailing period. Invalid responses count as incorrect and are also reported separately. For the full benchmark, record the dataset source, license, version, and selection method.

## Measurements

| Category | Metrics |
|---|---|
| Quality | Accuracy and invalid-answer rate |
| Energy | Batch energy in kWh; average energy per question |
| Carbon | Estimated emissions in g CO2e |
| Speed | Batch duration, request latency, output tokens per second |
| Generation | Input and output token counts |
| Reproducibility | Model identity, quantization, hardware, runtime version, configuration, timestamps |

Interpret accuracy and energy per completed question together.

## Project structure

```text
green-local-llm/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── experiments.yaml
├── data/
│   ├── benchmark_questions.jsonl
│   └── questions.jsonl
├── models/
│   └── README.md
├── src/
│   ├── model_client.py
│   ├── runner.py
│   ├── tracking.py
│   ├── evaluation.py
│   └── results.py
├── scripts/
│   └── run_experiments.py
├── results/
│   ├── raw/
│   └── summaries/
├── notebooks/
│   └── analytics.ipynb
└── figures/
```

| Location | Responsibility |
|---|---|
| `config/` | Experiment settings without editing Python |
| `data/` | Questions and answer keys |
| `models/` | Model documentation or manually managed files; avoid duplicating runtime-managed downloads |
| `src/model_client.py` | Communicate with the local runtime |
| `src/runner.py` | Coordinate experiments |
| `src/tracking.py` | Manage energy tracking |
| `src/evaluation.py` | Extract and score answers |
| `src/results.py` | Save consistent records |
| `scripts/` | Entry point for launching experiments |
| `results/raw/` | Original responses, tracking output, and metadata |
| `results/summaries/` | Derived comparison tables |
| `notebooks/` | Analyze saved experiments |
| `figures/` | Exported charts for the poster or report |

The analysis notebook is planned for the results phase. Large model files and virtual environments should be excluded from Git.

## Team responsibilities

| Owner | Responsibilities |
|---|---|
| Developer / experiment lead | Local model setup, benchmark coding, energy tracking, execution |
| Partner / evaluation lead | Verified dataset, scoring specification, result validation, charts, methodology, poster draft |
| Both | Experiment design, integration, interpretation, limitations, final presentation |

Agree on result formats early and integrate one complete measured run before expanding the benchmark.

## Milestones

- [ ] Confirm revised scope with the teacher.
- [x] Record the CPU model and select the local runtime for the pilot.
- [x] Select and identify the `gemma4:12b` configuration.
- [x] Complete the ten-question Gemma smoke test.
- [x] Complete a ten-question measured pilot.
- [ ] Run the expanded 30-question benchmark.
- [ ] Validate scoring and raw result formats.
- [ ] Execute repeated controlled experiments.
- [ ] Analyze quality-energy-latency tradeoffs.
- [ ] Deliver the notebook, raw results, reproducibility instructions, and poster.

## Limitations

CodeCarbon produces estimates whose reliability depends on available hardware interfaces and fallback methods. Document the tracking method, scope, sampling settings, and carbon-intensity source. Machine-level measurements may include unrelated system activity.

Use the computing location for emissions assumptions. Report energy alongside emissions, since carbon estimates depend on the electricity mix.

The study covers the tracked inference workload. Conclusions apply to the tested machine, dataset, Ollama version, and Gemma configuration.

## Expected outcome

Report Gemma's answer accuracy, energy per completed question, and response time on the test laptop, with the variability across runs.

