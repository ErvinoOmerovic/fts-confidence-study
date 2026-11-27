import { rowSeed } from "../../lib/metrics";
import { DEFAULT_SEED } from "../../lib/seeds";
import type { AnalysisRunSummary, ResultDetail, SampleRow } from "../../lib/types";

export type AnalysisMode = "failures" | "errors" | "judge" | "reasoning" | "all";
export type AnalysisOrder = "default" | "tokens" | "random";
export type ReasoningScope = "either" | "model" | "judge";
export type ReviewState = "unreviewed" | "confirmed" | "corrected" | "all";

/** Apply a saved human review to the matching row, keeping other rows untouched. */
export function withReview(rows: SampleRow[], updated: ResultDetail): SampleRow[] {
  return rows.map((row) =>
    row.result_id === updated.result_id
      ? {
          ...row,
          correct: updated.correct,
          deterministic_correct: updated.deterministic_correct,
          judge_correct: updated.judge_correct,
          human_correct: updated.human_correct,
          human_reviewed_at: updated.human_reviewed_at,
        }
      : row
  );
}

export function isIncorrectReviewCandidate(row: SampleRow): boolean {
  if (row.error_type === "provider_error") return false;
  return (
    (row.deterministic_correct ?? row.correct) === false ||
    row.judge_correct != null ||
    row.judge_evaluation != null ||
    row.judge_used
  );
}

export function reasoningScore(row: SampleRow, scope: ReasoningScope): number {
  if (scope === "model") return row.reasoning_tokens ?? 0;
  if (scope === "judge") return row.judge_reasoning_tokens ?? 0;
  return Math.max(row.reasoning_tokens ?? 0, row.judge_reasoning_tokens ?? 0);
}

/** The smallest score in the highest 10% of rows that contain reasoning tokens. */
export function reasoningOutlierThreshold(
  rows: SampleRow[],
  scope: ReasoningScope
): number | null {
  const scores = rows
    .map((row) => reasoningScore(row, scope))
    .filter((score) => score > 0)
    .sort((a, b) => a - b);
  if (scores.length === 0) return null;
  return scores[Math.ceil(scores.length * 0.9) - 1] ?? null;
}

export function filterRows(
  rows: SampleRow[],
  mode: AnalysisMode,
  query: string,
  reasoningScope: ReasoningScope,
  reviewState: ReviewState = "unreviewed"
): SampleRow[] {
  const normalized = query.trim().toLowerCase();
  const outlierThreshold = reasoningOutlierThreshold(rows, reasoningScope);
  return rows.filter((row) => {
    if (mode === "failures") {
      if (!isIncorrectReviewCandidate(row)) return false;
      // Human review is allowed to override an LLM judge. Keep deterministic
      // failures in the queue even when the judge changed the effective verdict.
      if (reviewState === "unreviewed" && row.human_correct != null) return false;
      if (reviewState === "confirmed" && row.human_correct !== false) return false;
      if (reviewState === "corrected" && row.human_correct !== true) return false;
    }
    if (mode === "errors" && (!row.error_type || row.error_type === "answer_format")) {
      return false;
    }
    if (mode === "judge" && !row.judge_evaluation) return false;
    if (
      mode === "reasoning" &&
      (outlierThreshold == null || reasoningScore(row, reasoningScope) < outlierThreshold)
    ) {
      return false;
    }
    if (!normalized) return true;
    return [
      row.question,
      row.truth,
      row.prediction,
      row.judge_evaluation ?? "",
      row.error_message ?? "",
      row.error_details ?? "",
      row.model,
    ].some((value) => value.toLowerCase().includes(normalized));
  });
}

export function orderRows(
  rows: SampleRow[],
  order: AnalysisOrder,
  seed: number,
  reasoningScope: ReasoningScope
): SampleRow[] {
  const next = [...rows];
  if (order === "tokens") {
    next.sort((a, b) => reasoningScore(b, reasoningScope) - reasoningScore(a, reasoningScope));
    return next;
  }
  if (order === "random") {
    next.sort((a, b) => seededRank(a.result_id, seed) - seededRank(b.result_id, seed));
    return next;
  }
  next.sort((a, b) => {
    if (a.correct !== b.correct) return a.correct ? 1 : -1;
    if (Boolean(a.error_type) !== Boolean(b.error_type)) return a.error_type ? -1 : 1;
    return (a.sample_index ?? a.index) - (b.sample_index ?? b.index);
  });
  return next;
}

export function findComparableRow(
  selected: SampleRow | null,
  candidates: SampleRow[],
  sameBenchmark: boolean
): SampleRow | null {
  if (!selected) return null;
  const exactQuestion = candidates.find((row) => row.question === selected.question);
  if (exactQuestion) return exactQuestion;
  if (!sameBenchmark) return null;
  return (
    candidates.find(
      (row) => selected.sample_index != null && row.sample_index === selected.sample_index
    ) ?? candidates.find((row) => row.index === selected.index) ?? null
  );
}

/**
 * One run per modulation seed of the run's model, benchmark and modulation, ordered by seed.
 *
 * The given run represents its own seed. For other seeds, runs over the same sample range
 * are preferred, then the latest run.
 */
export function seedSiblingRuns(
  run: AnalysisRunSummary,
  runs: AnalysisRunSummary[]
): AnalysisRunSummary[] {
  const sameRange = (candidate: AnalysisRunSummary) =>
    candidate.sample_start === run.sample_start && candidate.sample_end === run.sample_end;
  const bySeed = new Map<number, AnalysisRunSummary>([[runSeed(run), run]]);
  const candidates = runs
    .filter(
      (candidate) =>
        candidate.model === run.model &&
        candidate.benchmark === run.benchmark &&
        candidate.modulation === run.modulation &&
        runSeed(candidate) !== runSeed(run)
    )
    .sort((a, b) => Number(sameRange(b)) - Number(sameRange(a)) || b.run_id - a.run_id);
  for (const candidate of candidates) {
    if (!bySeed.has(runSeed(candidate))) bySeed.set(runSeed(candidate), candidate);
  }
  return [...bySeed.values()].sort((a, b) => runSeed(a) - runSeed(b));
}

export function runSeed(run: AnalysisRunSummary): number {
  return run.seed ?? DEFAULT_SEED;
}

/** The results of one benchmark sample, one row per seed. */
export interface SampleGroup {
  key: string;
  sampleIndex: number;
  rows: SampleRow[];
}

/** Group rows by sample; each group keeps one row per seed, ordered by seed. */
export function groupBySample(rows: SampleRow[]): SampleGroup[] {
  const groups = new Map<number, SampleRow[]>();
  for (const row of rows) {
    const index = row.sample_index ?? row.index;
    groups.set(index, [...(groups.get(index) ?? []), row]);
  }
  return [...groups.entries()].map(([sampleIndex, groupRows]) => ({
    key: `sample-${sampleIndex}`,
    sampleIndex,
    rows: groupRows.sort((a, b) => rowSeed(a) - rowSeed(b) || a.result_id - b.result_id),
  }));
}

/** Groups with at least one row in the filtered view, ordered like single rows would be. */
export function visibleGroups(
  groups: SampleGroup[],
  visible: SampleRow[],
  order: AnalysisOrder,
  seed: number,
  reasoningScope: ReasoningScope
): SampleGroup[] {
  const visibleIds = new Set(visible.map((row) => row.result_id));
  const next = groups.filter((group) => group.rows.some((row) => visibleIds.has(row.result_id)));
  const correctShare = (group: SampleGroup) =>
    group.rows.filter((row) => row.correct).length / group.rows.length;
  const errorCount = (group: SampleGroup) => group.rows.filter((row) => row.error_type).length;
  const maxReasoning = (group: SampleGroup) =>
    Math.max(...group.rows.map((row) => reasoningScore(row, reasoningScope)));
  if (order === "tokens") return next.sort((a, b) => maxReasoning(b) - maxReasoning(a));
  if (order === "random") {
    return next.sort(
      (a, b) => seededRank(a.sampleIndex, seed) - seededRank(b.sampleIndex, seed)
    );
  }
  return next.sort(
    (a, b) =>
      correctShare(a) - correctShare(b) ||
      errorCount(b) - errorCount(a) ||
      a.sampleIndex - b.sampleIndex
  );
}

/** Short outcome of one seed's result, e.g. "Seed 3 · Incorrect · Error". */
export function seedOutcomeLabel(row: SampleRow): string {
  const outcome = row.correct ? "Correct" : "Incorrect";
  return `Seed ${rowSeed(row)} · ${outcome}${row.error_type ? " · Error" : ""}`;
}

function seededRank(id: number, seed: number): number {
  let x = Math.imul(id ^ seed, 0x45d9f3b);
  x = Math.imul(x ^ (x >>> 16), 0x45d9f3b);
  return (x ^ (x >>> 16)) >>> 0;
}
