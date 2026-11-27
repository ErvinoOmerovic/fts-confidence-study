import type { AnalysisRunSummary, SampleRow } from "../../lib/types";
import type { ComboSummary } from "../../lib/metrics";
import { deterministicCorrect } from "../../lib/metrics";

export interface RunOverviewStats {
  correct: number;
  strictCorrect: number;
  incorrect: number;
  errors: number;
  errorRate: number;
  avgTime: number;
  avgTokens: number | null;
  totalPromptTokens: number | null;
  totalCompletionTokens: number | null;
  judged: number;
  reasoning: number;
}

export function rowsForRunCombo(
  rows: SampleRow[],
  combo: ComboSummary,
  runId: number
): SampleRow[] {
  return rows.filter(
    (row) =>
      row.run_id === runId &&
      row.benchmark === combo.benchmark &&
      row.modulation === combo.modulation &&
      row.model === combo.model
  );
}

export function rowsForRun(rows: SampleRow[], runId: number): SampleRow[] {
  return rows.filter((row) => row.run_id === runId);
}

export function runOverviewStats(rows: SampleRow[]): RunOverviewStats {
  const tokenRows = rows.filter((row) => row.total_tokens != null);
  const promptTokenRows = rows.filter((row) => row.prompt_tokens != null);
  const completionTokenRows = rows.filter((row) => row.completion_tokens != null);
  const totalTokens = tokenRows.length
    ? tokenRows.reduce((sum, row) => sum + (row.total_tokens ?? 0), 0)
    : null;
  const totalTime = rows.reduce((sum, row) => sum + (row.time ?? 0), 0);
  const correct = rows.filter((row) => row.correct).length;
  const errors = rows.filter((row) => row.error_type != null).length;

  return {
    correct,
    strictCorrect: rows.filter(deterministicCorrect).length,
    incorrect: rows.length - correct,
    errors,
    errorRate: rows.length ? errors / rows.length : 0,
    avgTime: rows.length ? totalTime / rows.length : 0,
    avgTokens: totalTokens == null ? null : totalTokens / tokenRows.length,
    totalPromptTokens: promptTokenRows.length
      ? promptTokenRows.reduce((sum, row) => sum + (row.prompt_tokens ?? 0), 0)
      : null,
    totalCompletionTokens: completionTokenRows.length
      ? completionTokenRows.reduce((sum, row) => sum + (row.completion_tokens ?? 0), 0)
      : null,
    judged: rows.filter((row) => row.judge_used).length,
    reasoning: rows.filter((row) => (row.reasoning_tokens ?? 0) > 0).length,
  };
}

export function runCoverage(
  completed: number,
  summary: AnalysisRunSummary | null
): { total: number | null; fraction: number | null } {
  const total = summary?.benchmark_size ?? null;
  if (total == null || total <= 0) return { total: null, fraction: null };
  return { total, fraction: Math.min(completed / total, 1) };
}
