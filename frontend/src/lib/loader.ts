import { API } from "./api";
import { getJson } from "./http";
import { resultsCache, runSamplesCache, runsCache } from "./evaluationCache";
import type { AnalysisRunSummary, Dimensions, SampleRow } from "./types";

// Cached loads are shared between views, so they take no AbortSignal: a view
// that unmounts ignores the response while the request still fills the cache.

export function loadAllRuns(): Promise<AnalysisRunSummary[]> {
  return runsCache.load("all", fetchAllRuns);
}

async function fetchAllRuns(): Promise<AnalysisRunSummary[]> {
  const pageSize = 2_000;
  const runs: AnalysisRunSummary[] = [];
  while (true) {
    const page = await getJson<AnalysisRunSummary[]>(
      API.runsPage(pageSize, runs.length),
      "Runs could not be loaded"
    );
    runs.push(...page);
    if (page.length < pageSize) return runs;
  }
}

export async function loadAllSamples(): Promise<SampleRow[]> {
  return resultsCache.load("all", fetchAllSamples);
}

async function fetchAllSamples(): Promise<SampleRow[]> {
  const pageSize = 5000;
  const rows: SampleRow[] = [];
  while (true) {
    const page = await getJson<SampleRow[]>(
      API.resultsPage(pageSize, rows.length),
      "Results could not be loaded"
    );
    rows.push(...page);
    if (page.length < pageSize) return rows;
  }
}

export function loadAllRunSamples(runId: number): Promise<SampleRow[]> {
  return runSamplesCache.load(runId, () => fetchAllRunSamples(runId));
}

async function fetchAllRunSamples(runId: number): Promise<SampleRow[]> {
  const pageSize = 10_000;
  const rows: SampleRow[] = [];
  while (true) {
    const page = await getJson<SampleRow[]>(
      API.runResultsPage(runId, pageSize, rows.length),
      `Results for run #${runId} could not be loaded`
    );
    rows.push(...page);
    if (page.length < pageSize) return rows;
  }
}

export function discoveredDimensions(rows: SampleRow[]): Dimensions {
  const b = new Set<string>();
  const m = new Set<string>();
  const mo = new Set<string>();
  for (const r of rows) {
    b.add(r.benchmark);
    mo.add(r.modulation);
    m.add(r.model);
  }
  return {
    benchmarks: [...b].sort(),
    modulations: [...mo].sort(),
    models: [...m].sort(),
  };
}
