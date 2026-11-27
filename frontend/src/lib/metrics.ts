import { DEFAULT_SEED } from "./seeds";
import type { SampleRow } from "./types";

export interface SummaryKPIs {
  samples: number;
  accuracy: number;
  strictAccuracy: number;
  avgTime: number;
  nBenchmarks: number;
  nModulations: number;
  nModels: number;
  nCombos: number;
  errors: number;
  errorRate: number;
  formatIssues: number;
  formatAccepted: number;
  formatRejected: number;
  formatJudgeErrors: number;
}

export function summaryKpis(rows: SampleRow[]): SummaryKPIs {
  if (!rows.length) {
    return {
      samples: 0,
      accuracy: 0,
      strictAccuracy: 0,
      avgTime: 0,
      nBenchmarks: 0,
      nModulations: 0,
      nModels: 0,
      nCombos: 0,
      errors: 0,
      errorRate: 0,
      formatIssues: 0,
      formatAccepted: 0,
      formatRejected: 0,
      formatJudgeErrors: 0,
    };
  }
  const combos = new Set<string>();
  const bs = new Set<string>();
  const ms = new Set<string>();
  const mos = new Set<string>();
  let correct = 0;
  let strictCorrect = 0;
  let totalTime = 0;
  let errors = 0;
  let formatIssues = 0;
  let formatAccepted = 0;
  let formatRejected = 0;
  let formatJudgeErrors = 0;
  for (const r of rows) {
    combos.add(`${r.benchmark}|${r.modulation}|${r.model}`);
    bs.add(r.benchmark);
    ms.add(r.model);
    mos.add(r.modulation);
    if (r.correct) correct++;
    if (deterministicCorrect(r)) strictCorrect++;
    if (r.error_type) errors++;
    if (r.error_type === "answer_format") {
      formatIssues++;
      if (r.judge_error) formatJudgeErrors++;
      else if (r.judge_correct === true) formatAccepted++;
      else if (r.judge_correct === false) formatRejected++;
    }
    totalTime += r.time ?? 0;
  }
  return {
    samples: rows.length,
    accuracy: correct / rows.length,
    strictAccuracy: strictCorrect / rows.length,
    avgTime: totalTime / rows.length,
    nBenchmarks: bs.size,
    nModulations: mos.size,
    nModels: ms.size,
    nCombos: combos.size,
    errors,
    errorRate: errors / rows.length,
    formatIssues,
    formatAccepted,
    formatRejected,
    formatJudgeErrors,
  };
}

/**
 * Metrics of one benchmark/modulation/model combination.
 *
 * Rates are averaged over the modulation seeds, so every seed counts equally regardless
 * of how many samples were evaluated with it. Counts are totals over all seeds.
 */
export interface ComboSummary {
  benchmark: string;
  modulation: string;
  model: string;
  accuracy: number;
  strictAccuracy: number;
  avgTime: number;
  totalTokens: number | null;
  samples: number;
  errors: number;
  errorRate: number;
  /** Number of distinct modulation seeds the metrics are averaged over. */
  seeds: number;
}

export function rowSeed(row: SampleRow): number {
  return row.seed ?? DEFAULT_SEED;
}

function groupRows<K>(rows: SampleRow[], keyOf: (row: SampleRow) => K): Map<K, SampleRow[]> {
  const groups = new Map<K, SampleRow[]>();
  for (const row of rows) {
    const key = keyOf(row);
    const group = groups.get(key);
    if (group) group.push(row);
    else groups.set(key, [row]);
  }
  return groups;
}

function mean(values: number[]): number {
  return values.reduce((sum, value) => sum + value, 0) / values.length;
}

/** Mean over the seeds of a per-seed rate; every seed counts equally. */
export function seedAveraged(rows: SampleRow[], rate: (seedRows: SampleRow[]) => number): number {
  return mean([...groupRows(rows, rowSeed).values()].map(rate));
}

function shareOf(rows: SampleRow[], predicate: (row: SampleRow) => boolean): number {
  return rows.filter(predicate).length / rows.length;
}

/** Adjudicated accuracy averaged over the seeds. */
export function seedAveragedAccuracy(rows: SampleRow[]): number {
  return seedAveraged(rows, (seedRows) => shareOf(seedRows, (row) => row.correct));
}

function comboSummary(rows: SampleRow[]): ComboSummary {
  const { benchmark, modulation, model } = rows[0];
  const hasCompleteTokenData = rows.every((row) => row.total_tokens != null);
  const errors = rows.filter((row) => row.error_type).length;
  return {
    benchmark,
    modulation,
    model,
    accuracy: seedAveragedAccuracy(rows),
    strictAccuracy: seedAveraged(rows, (seedRows) => shareOf(seedRows, deterministicCorrect)),
    avgTime: seedAveraged(rows, (seedRows) => mean(seedRows.map((row) => row.time ?? 0))),
    totalTokens: hasCompleteTokenData
      ? rows.reduce((sum, row) => sum + (row.total_tokens ?? 0), 0)
      : null,
    samples: rows.length,
    errors,
    errorRate: seedAveraged(rows, (seedRows) => shareOf(seedRows, (row) => Boolean(row.error_type))),
    seeds: new Set(rows.map(rowSeed)).size,
  };
}

function comboKey(row: SampleRow): string {
  return `${row.benchmark}|${row.modulation}|${row.model}`;
}

function compareCombos(a: ComboSummary, b: ComboSummary): number {
  return (
    a.benchmark.localeCompare(b.benchmark) ||
    a.modulation.localeCompare(b.modulation) ||
    a.model.localeCompare(b.model)
  );
}

export function perComboSummary(rows: SampleRow[]): ComboSummary[] {
  return [...groupRows(rows, comboKey).values()].map(comboSummary).sort(compareCombos);
}

export function deterministicCorrect(row: SampleRow): boolean {
  return row.deterministic_correct ?? row.correct;
}

/** A combination's metrics together with the runs (one or more per seed) they come from. */
export interface RunGroupSummary extends ComboSummary {
  /** The first run of the group. */
  runId: number;
  runIds: number[];
}

export function perRunGroupSummary(rows: SampleRow[]): RunGroupSummary[] {
  return [...groupRows(rows, comboKey).values()]
    .map((comboRows) => {
      const runIds = [...new Set(comboRows.map((row) => row.run_id))].sort((a, b) => a - b);
      return { ...comboSummary(comboRows), runId: runIds[0], runIds };
    })
    .sort((a, b) => a.runId - b.runId || compareCombos(a, b));
}


export interface PivotMatrix {
  models: string[];
  modulations: string[];
  values: (number | null)[][]; // values[modelIdx][modIdx]
}

export function accuracyMatrix(
  rows: SampleRow[],
  benchmark: string
): PivotMatrix {
  const sub = rows.filter((r) => r.benchmark === benchmark);
  const summary = perComboSummary(sub);
  const models = [...new Set(summary.map((s) => s.model))].sort();
  const modulations = [...new Set(summary.map((s) => s.modulation))].sort();
  const values: (number | null)[][] = models.map(() =>
    modulations.map(() => null)
  );
  const modelIndexes = new Map(models.map((model, index) => [model, index]));
  const modulationIndexes = new Map(
    modulations.map((modulation, index) => [modulation, index])
  );
  for (const s of summary) {
    const mi = modelIndexes.get(s.model);
    const ki = modulationIndexes.get(s.modulation);
    if (mi === undefined || ki === undefined) continue;
    values[mi][ki] = s.accuracy;
  }
  return { models, modulations, values };
}

export function deltaMatrix(
  pivot: PivotMatrix,
  baseline: string
): PivotMatrix | null {
  const bIdx = pivot.modulations.indexOf(baseline);
  if (bIdx < 0) return null;
  const values = pivot.values.map((row) => {
    const base = row[bIdx];
    return row.map((v) => (v == null || base == null ? null : v - base));
  });
  return { models: pivot.models, modulations: pivot.modulations, values };
}


export interface StressItem {
  index: number;
  truth: string;
  correctCount: number;
  total: number;
}

export function errorIntersection(
  rows: SampleRow[],
  benchmark: string,
  modulation: string
): StressItem[] {
  const sub = rows.filter(
    (r) => r.benchmark === benchmark && r.modulation === modulation
  );
  if (!sub.length) return [];
  const nModels = new Set(sub.map((r) => r.model)).size;
  const byIndex = new Map<
    number,
    { correct: number; truth: string; models: Set<string> }
  >();
  for (const r of sub) {
    const bucket = byIndex.get(r.index) ?? {
      correct: 0,
      truth: r.truth,
      models: new Set<string>(),
    };
    bucket.models.add(r.model);
    if (r.correct) bucket.correct += 1;
    byIndex.set(r.index, bucket);
  }
  const out: StressItem[] = [];
  for (const [index, b] of byIndex) {
    if (b.models.size === nModels && b.correct === 0) {
      out.push({ index, truth: b.truth, correctCount: 0, total: b.models.size });
    }
  }
  return out.sort((a, b) => a.index - b.index);
}
