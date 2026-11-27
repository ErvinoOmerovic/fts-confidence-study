export const API = {
  available: "/api/available",
  createModulationDefinition: "/api/modulations/definitions",
  modulationDefinitions: "/api/modulations/definitions",
  createModulations: "/api/modulations/create",
  runOptions: "/api/run-options",
  runs: "/api/runs",
  queuedRun: (jobId: string) => `/api/runs/queue/${encodeURIComponent(jobId)}`,
  runTemplates: "/api/run-templates",
  runTemplate: (templateId: number) => `/api/run-templates/${templateId}`,
  runChains: "/api/run-chains",
  runChain: (chainId: number) => `/api/run-chains/${chainId}`,
  startRunChain: (chainId: number) => `/api/run-chains/${chainId}/start`,
  runsPage: (limit: number, offset: number) =>
    `/api/runs?limit=${limit}&offset=${offset}`,
  run: (runId: number) => `/api/runs/${runId}`,
  runResultsPage: (runId: number, limit: number, offset: number) =>
    `/api/runs/${runId}/results?limit=${limit}&offset=${offset}`,
  resultDetail: (resultId: number) => `/api/results/${resultId}`,
  resultReview: (resultId: number) => `/api/results/${resultId}/review`,
  judges: "/api/judges",
  judgeRun: (runId: number) => `/api/runs/${runId}/judge`,
  judgeJob: (jobId: string) => `/api/judge-jobs/${encodeURIComponent(jobId)}`,
  stopJudgeJob: (jobId: string) =>
    `/api/judge-jobs/${encodeURIComponent(jobId)}/stop`,
  rerunErrors: "/api/runs/rerun-errors",
  diagnosticPreview: "/api/diagnostics/preview",
  runDiagnostics: (jobId: string, after = 0) =>
    `/api/runs/${encodeURIComponent(jobId)}/diagnostics?after=${after}`,
  status: "/api/status",
  results: "/api/results",
  resultsPage: (limit: number, offset: number) =>
    `/api/results?limit=${limit}&offset=${offset}`,
  chatOptions: "/api/chat/options",
  chatSamples: "/api/chat/samples",
  chatSample: (benchmark: string, modulation: string, index: number, seed: number) =>
    `/api/chat/sample/${encodeURIComponent(benchmark)}/${encodeURIComponent(modulation)}/${index}?seed=${seed}`,
  chatStream: "/api/chat/stream",
  chatEvaluate: "/api/chat/evaluate",
};
