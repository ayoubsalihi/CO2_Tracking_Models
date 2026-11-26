# Green Local LLM Benchmark

A student research project comparing the answer quality, energy consumption, and speed of language models running locally on one computer.

**Status:** planning and measurement pilot. Implementation and benchmark results are not yet available.

## Project idea

Can we reduce the energy needed to answer questions with a local language model while maintaining acceptable answer quality?

We will run the same set of questions through different model configurations, estimate their energy use and carbon emissions, and compare the tradeoffs. The contribution is a reproducible experimental comparison, not the creation of a new language model.

## Scope

- Run existing models locally; no external inference API.
- Benchmark text inference, not model training or fine-tuning.
- Compare quantization levels within the same model checkpoint.
- Optionally compare model families and sizes.
- Produce a notebook, raw results, charts, and a poster.

**Academic alignment:** Project 49 originally covers training energy and a classical ML versus deep learning comparison. This proposal changes the scope to local LLM inference and requires agreement with the teacher. It does not reproduce the original training footprint of downloaded models.

## Test machine

| Component | Available hardware |
|---|---|
| Processor | Intel Core i7, 8th generation; exact model to record |
| Memory | 32 GB RAM |
| Storage | 512 GB SSD; free space to check |
| GPU | Intel(R) UHD Graphics 620 |
| Initial execution plan | CPU-only pilot, subject to hardware confirmation |

All primary benchmark configurations will run on this same machine. Model feasibility and execution time will be checked with a small pilot before full experiments.

## Candidate experiments

| Experiment | Comparison | Purpose |
|---|---|---|
| Core benchmark | One small Qwen checkpoint in two quantization formats | Study the effect of quantization |
| Optional extension | A second Qwen model size | Study the practical size-quality-energy tradeoff |
| Additional candidate | Gemma via the requested Ollama tag `gemma4:12b` | Explore a larger model if the pilot is practical |

Exact model identifiers, revisions, quantization formats, and file hashes must be recorded before measurement. Gemma is a candidate, not a confirmed configuration.

A comparison between a small Qwen model and a larger Gemma model changes both family and size. It supports a comparison of complete configurations on this machine, not a claim that architecture alone caused the difference.

## Proposed technical stack

| Tool | Role |
|---|---|
| Python + virtual environment | Experiment automation |
| Ollama or llama.cpp | Local model execution; choose one runtime for the main comparison |
| Python HTTP client | Send requests to the local runtime |
| CodeCarbon | Estimate energy consumption and carbon emissions |
| pandas | Process and summarize results |
| Matplotlib / Seaborn | Create charts |
| Jupyter Notebook | Present analysis and methodology |
| JSONL / CSV | Store questions, responses, and measurements |
| YAML | Store experiment configuration |
| Git / GitHub | Version code, configuration, and documentation |

Ollama is a convenient candidate for the requested model tag. The runtime choice remains to be finalized. Package and runtime versions will be pinned during implementation.

## Local architecture

```mermaid
flowchart TD
    subgraph PC["Test computer"]
        A["Questions and configuration"] --> B["Python experiment runner"]
        B --> C["Local runtime and model"]
        C --> B
        B --> D["Responses and evaluation"]
        E["CodeCarbon machine tracking"] --> F["Energy measurements"]
        D --> G["Saved experiment results"]
        F --> G
        G --> H["Notebook and charts"]
    end
```

A local runtime may expose a localhost HTTP endpoint. This is communication between programs on the same computer, not a cloud model API.

The runner starts and stops tracking around the question batch. Because the model runtime is a separate process, tracking must cover its workload rather than only the Python client.

## Experimental protocol

1. Validate the dataset, configuration, model identity, and runtime.
2. Load one model at a time and record loading separately.
3. Perform an excluded warm-up.
4. Start energy tracking.
5. Send the fixed question batch sequentially.
6. Wait for all responses, then stop tracking.
7. Score responses outside the measured interval.
8. Save raw outputs, measurements, and environment metadata.
9. Repeat each configuration at least three times, varying execution order.
10. Report averages and variability.

### Controls

- Same questions, question order, prompt instructions, and scoring rules.
- Fixed context limit, output-token cap, thread settings, and generation parameters where comparable.
- Record each model's native chat template and reasoning mode.
- Keep the laptop plugged in with a consistent power mode.
- Close unrelated workloads and keep cooling conditions consistent.
- Distinguish model loading, warm-up, inference, and evaluation.
- Measure batches rather than claiming precise energy readings for short individual answers.
- For the quantization study, change only quantization and preserve the checkpoint.

## Evaluation data

Use a fixed set of multiple-choice questions with verified answers. Begin with ten questions for a technical pilot; choose the full benchmark size after reviewing runtime and dataset quality.

Each JSONL line contains one item:

```json
{"id":"q001","question":"What is 2 + 2? A) 3 B) 4 C) 5","answer":"B"}
```

The example illustrates the format only; it is not a sufficient benchmark. The answer key is used by the evaluator and must not be included in prompts.

Define answer extraction rules before full experiments. Invalid responses count as incorrect and are also reported separately. Record the dataset source, license, version, and selection method.

## Measurements

| Category | Metrics |
|---|---|
| Quality | Accuracy and invalid-answer rate |
| Energy | Batch energy in kWh; average energy per question |
| Carbon | Estimated emissions in g CO2e |
| Speed | Batch duration, request latency, output tokens per second |
| Generation | Input and output token counts |
| Reproducibility | Model identity, quantization, hardware, runtime version, configuration, timestamps |

Energy per output token is supplementary: tokenizers differ between model families, and a short incorrect answer is not an improvement. Quality and energy per completed question should be interpreted together.

## Project structure

```text
green-local-llm/
├── README.md
├── requirements.txt
├── .gitignore
├── configs/
│   └── experiments.yaml
├── data/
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
│   └── analysis.ipynb
└── figures/
```

| Location | Responsibility |
|---|---|
| `configs/` | Experiment settings without editing Python |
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

This is the planned structure, not a claim that these modules already exist. Large model files and virtual environments should be excluded from Git.

## Team responsibilities

| Owner | Responsibilities |
|---|---|
| Developer / experiment lead | Local model setup, benchmark coding, energy tracking, configuration comparison, execution |
| Partner / evaluation lead | Verified dataset, scoring specification, result validation, charts, methodology, poster draft |
| Both | Experiment design, integration, interpretation, limitations, final presentation |

Agree on result formats early and integrate one complete measured run before expanding the benchmark.

## Milestones

- [ ] Confirm revised scope with the teacher.
- [ ] Record exact hardware and select the local runtime.
- [ ] Select and identify the initial Qwen configurations.
- [ ] Complete one Python-to-local-model request.
- [ ] Complete a ten-question measured pilot and inspect tracking logs.
- [ ] Validate scoring and raw result formats.
- [ ] Decide whether Gemma 12B is practical.
- [ ] Execute repeated controlled experiments.
- [ ] Analyze quality-energy-latency tradeoffs.
- [ ] Deliver the notebook, raw results, reproducibility instructions, and poster.

## Limitations

CodeCarbon produces estimates whose reliability depends on available hardware interfaces and fallback methods. Document the tracking method, scope, sampling settings, and carbon-intensity source. Machine-level measurements may include unrelated system activity.

Use the computing location for emissions assumptions. Report energy alongside emissions, since carbon estimates depend on the electricity mix.

The study covers the tracked inference workload. It does not measure original model training, hardware manufacturing, or a complete lifecycle footprint. Conclusions apply to the tested machine, dataset, runtime, and configurations.

## Expected outcome

Identify which tested configuration offers the most useful balance of answer quality, energy consumption, and response time. Report measured results and uncertainty without assuming in advance that a smaller or more quantized model will always be better.

