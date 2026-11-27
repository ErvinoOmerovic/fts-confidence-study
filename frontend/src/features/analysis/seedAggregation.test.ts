import { describe, expect, it } from "vitest";
import type { AnalysisRunSummary, SampleRow } from "../../lib/types";
import {
  filterRows,
  groupBySample,
  seedOutcomeLabel,
  seedSiblingRuns,
  visibleGroups,
} from "./analysisRows";

function run(runId: number, seed: number, overrides: Partial<AnalysisRunSummary> = {}): AnalysisRunSummary {
  return {
    run_id: runId,
    model: "model",
    benchmark: "benchmark",
    modulation: "custom",
    seed,
    system_prompt: "system",
    time_start: null,
    sample_start: 0,
    sample_end: 10,
    benchmark_size: 10,
    completed: 10,
    correct_count: 5,
    incorrect_count: 5,
    accuracy: 0.5,
    error_count: 0,
    judge_count: 0,
    thinking_count: 0,
    avg_reasoning_tokens: null,
    max_reasoning_tokens: null,
    avg_judge_reasoning_tokens: null,
    max_judge_reasoning_tokens: null,
    ...overrides,
  };
}

function row(resultId: number, sampleIndex: number, seed: number, correct: boolean, overrides: Partial<SampleRow> = {}): SampleRow {
  return {
    result_id: resultId,
    index: sampleIndex,
    sample_index: sampleIndex,
    question: `question ${sampleIndex} (seed ${seed})`,
    truth: "truth",
    prediction: "prediction",
    correct,
    time: null,
    prompt_tokens: null,
    completion_tokens: null,
    total_tokens: null,
    reasoning_tokens: null,
    judge_evaluation: null,
    judge_reasoning_tokens: null,
    judge_used: false,
    judge_error: null,
    error_type: null,
    error_message: null,
    error_details: null,
    benchmark: "benchmark",
    modulation: "custom",
    seed,
    model: "model",
    run_id: 100 + seed,
    ...overrides,
  };
}

describe("seedSiblingRuns", () => {
  it("returns one run per seed of the same variant", () => {
    const active = run(1, 0);
    const runs = [
      active,
      run(2, 1, { sample_end: 20 }),
      run(3, 1),
      run(4, 2),
      run(5, 2, { model: "other" }),
      run(6, 3, { modulation: "plain" }),
    ];

    expect(seedSiblingRuns(active, runs).map((item) => item.run_id)).toEqual([1, 3, 4]);
  });

  it("falls back to the latest run when no run covers the same range", () => {
    const active = run(1, 0);
    const runs = [active, run(2, 1, { sample_end: 20 }), run(7, 1, { sample_end: 30 })];

    expect(seedSiblingRuns(active, runs).map((item) => item.run_id)).toEqual([1, 7]);
  });

  it("keeps runs of other seeds out of plain variants", () => {
    const active = run(1, 0, { modulation: "plain" });

    expect(seedSiblingRuns(active, [active, run(2, 0, { modulation: "plain" })])).toEqual([active]);
  });
});

describe("sample groups", () => {
  const rows = [
    row(1, 0, 0, true),
    row(2, 0, 1, false, { error_type: "answer_format" }),
    row(3, 1, 1, false),
    row(4, 1, 0, false),
    row(5, 2, 0, true),
    row(6, 2, 1, true),
  ];

  it("groups the seeds of every sample in seed order", () => {
    const groups = groupBySample(rows);

    expect(groups.map((group) => group.sampleIndex)).toEqual([0, 1, 2]);
    expect(groups[1].rows.map((item) => item.result_id)).toEqual([4, 3]);
  });

  it("shows samples with any matching seed, least correct first", () => {
    const failures = filterRows(rows, "failures", "", "either");
    const groups = visibleGroups(groupBySample(rows), failures, "default", 1, "either");

    expect(groups.map((group) => group.sampleIndex)).toEqual([1, 0]);
  });

  it("labels the outcome of every seed", () => {
    expect(seedOutcomeLabel(rows[1])).toBe("Seed 1 · Incorrect · Error");
    expect(seedOutcomeLabel(rows[0])).toBe("Seed 0 · Correct");
  });
});
