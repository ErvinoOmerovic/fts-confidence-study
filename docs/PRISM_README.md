# PRISM

**PRISM – Performance Robustness Insights through Systematic Modulation**

PRISM is a research project for evaluating how robust large language models remain when exposed to context factors that are often treated as irrelevant, such as language, position, formatting, or emotional framing. The project focuses on making hidden performance degradation visible even when headline benchmark scores look strong.

## Quick Start

### Backend

```bash
cd backend
uv sync
```
Generate benchmark assets if needed:
```bash
cd backend
uv run main.py benchmark --benchmarks gsm8k
```

Run an evaluation:
```bash
cd backend
uv run main.py evaluate \
  --provider ollama \
  --models smollm2:1.7b \
  --benchmarks gsm8k \
  --modulations plain de \
  -n 10
```

Run the backend API:
```bash
cd backend
uv run main.py server --reload
```

Prerequisites:
- Python 3.12, which is required by the backend code
- Provider/model definitions in `backend/config/models.toml`
- For Ollama or LM Studio: for running LLMs locally
- For OpenRouter: `OPENROUTER_API_KEY` set if used in config

### Frontend

```bash
cd frontend
npm install
npm run dev
```

This starts the development server on `http://localhost:5173`.

### Docker

Run the frontend and backend API together:

```bash
docker compose up --build
```

The frontend is built and served at `http://localhost:5173`.
The FastAPI backend is available at `http://localhost:8000`

The backend creates `backend/output/results.db` with the required schema on
startup when it does not exist yet. The backend container sets a minimal
`NO_PROXY` value because some Docker
runtimes inject unbracketed IPv6 entries that `httpx` cannot parse.
