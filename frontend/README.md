# Frontend

The PRISM frontend is a React and TypeScript dashboard for configuring evaluation runs, inspecting run status, and exploring robustness results across models, benchmarks, and modulations.

## Stack

- React 
- TypeScript
- Vite
- Mantine UI
- ECharts
- React Router

## Current Role

The frontend is a dashboard for the PRISM backend API:

- It reads available providers, benchmarks, and modulation options from `/api/...` endpoints.
- It configures and submits evaluation runs, then polls run status until completion.
- It loads result samples and detail views for analysis, comparison, and human review.
- It supports a prompt-comparison chat workflow with streaming responses.

## Development Setup

```bash
cd frontend
npm install
npm run dev
```

The Vite dev server runs on `http://localhost:5173`.

Other scripts:

```bash
npm run build
npm run preview
```
