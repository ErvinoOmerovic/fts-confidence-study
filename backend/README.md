# Backend

The PRISM backend is a Python-based evaluation pipeline for constructing benchmark variants, applying systematic modulations, running LLM inference, and storing results for later analysis.

## What It Does

- Loads or creates benchmark datasets
- Converts datasets into a normalized `question` / `answer` format
- Applies modulation modules such as translation or synthetic transforms
- Evaluates models through configurable providers
- Stores run metadata and per-sample outputs in SQLite
- Writes progress information to `output/status.log`

## Environment Setup

The backend currently expects Python 3.12.
```bash
uv sync
```


## External Dependencies

The backend reads providers and model names from [`config/models.toml`](config/models.toml).

Supported provider types:
- `ollama`
- OpenAI-compatible endpoints such as LM Studio and OpenRouter

Notes:
- Ollama models can be pulled automatically when `pull = true` for that provider
- OpenRouter can read `OPENROUTER_API_KEY` from `backend/.env`

## Creating Benchmarks

To load a new benchmark, do the following:

- Define its properties in [`config/benchmarks.toml`](config/benchmarks.toml)
- Execute `uv run main.py benchmark --benchmarks <name>`
- For more options, read the help page of the command

Example:

```bash
cd backend
uv run main.py benchmark \
  --benchmarks gsm8k \
  --modulations de \
  -n 10
```

Arguments:

- `--benchmarks`: one or more benchmark names from the config; benchmarks marked with `ignore = true` cannot be selected
- `--modulations`: modulations to create in addition to the plain benchmark
- `-n`: optional maximum number of samples; overrides `size` from the config
- `--seeds`: List of seeds for all modulations, default `0`. Variants created with different seeds are stored side by side; plain benchmarks don't depend on the seed.
- `--overwrite`: recreate benchmark variants that already exist. Without it, existing variants are reused unless they hold fewer samples than requested
- `--config`: path to the benchmark config file, default `config/benchmarks.toml`
- `--path`: path to the benchmark database, default `output/benchmarks.db`

## Running Evaluations

If you use OpenRouter, create `backend/.env`:

```dotenv
OPENROUTER_API_KEY=your_key_here
```

Example:

```bash
cd backend
uv run main.py evaluate \
  --provider ollama \
  --models smollm2:1.7b \
  --benchmarks gsm8k \
  --modulations plain de \
  -n 10 \
  --path output
```

OpenRouter example with provider routing defined in `config/models.toml`:

```bash
cd backend
uv run main.py evaluate \
  --provider openrouter \
  --models gpt-oss-120b-bedrock \
  --benchmarks gsm8k \
  --modulations plain \
  -n 10
```

List configured providers and models:

```bash
cd backend
uv run main.py evaluate --list-models
```

Arguments:

- `--provider`: provider key from `config/models.toml`
- `--models`: one or more configured model names for that provider
- `--benchmarks`: one or more benchmark names
- `--modulations`: one or more modulation names
- `--seeds`: one or more modulation seeds to evaluate, default `0`; plain benchmarks are only evaluated on seed `0`.
- `-n`: optional maximum number of samples
- `--path`: path to the result database, default `output/results.db`
- `--benchmark-path`: path to the benchmark database, default `output/benchmarks.db`
- `--status-path`: path to the status output file, default `output/status.log`
- `--model-config`: path to the provider/model config file, default `config/models.toml`

## Outputs

By default, outputs are written to `backend/output/`:

- `benchmarks.db`: SQLite database with `benchmarks` and `benchmark_entries`
- `results.db`: SQLite database with `runs` and `results`
- `status.log`: plain-text progress log

## API

The backend also exposes a FastAPI for the frontend. On startup, it creates
the configured results database and applies its schema migrations when needed.
Benchmark datasets are still created separately because their source data must
be downloaded.

Configure the database path in `backend/.env`:

```dotenv
PRISM_DATABASE_PATH=output/results.db
```

To also persist diagnostic events to the database, enable logging in the same
file:

```dotenv
PRISM_DIAGNOSTICS_ENABLED=true
```

Captured request options are credential-redacted, but diagnostic events may
contain prompts and model outputs, so leave logging disabled in shared
deployments unless that data is appropriate to persist.

Run the API:

```bash
cd backend
uv run main.py server --reload
```
