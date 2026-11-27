import { describe, expect, it } from "vitest";
import type { AnalysisRunSummary, SampleRow } from "../../lib/types";
import { runCoverage, runOverviewStats } from "./runOverview";

function row(overrides: Partial<SampleRow> = {}): SampleRow {
  return {
    result_id: 1,
    index: 0,
    question: "question",
    truth: "answer",
    prediction: "answer",
    correct: true,
    deterministic_correct: true,
    time: 2,
    prompt_tokens: 10,
    completion_tokens: 5,
    total_tokens: 15,
    reasoning_tokens: 3,
    judge_evaluation: null,
    judge_reasoning_tokens: null,
    judge_used: false,
    judge_error: null,
    error_type: null,
    error_message: null,
    error_details: null,
    benchmark: "toy",
    modulation: "plain",
    model: "model",
    run_id: 1,
    ...overrides,
  };
}

describe("runOverviewStats", () => {
  it("summarizes final and deterministic outcomes, errors, tokens, and signals", () => {
    const stats = runOverviewStats([
      row({ judge_used: true }),
      row({
        result_id: 2,
        correct: false,
        deterministic_correct: false,
        time: 4,
        prompt_tokens: 20,
        completion_tokens: 10,
        total_tokens: 30,
        reasoning_tokens: null,
        error_type: "provider_error",
      }),
    ]);

    expect(stats).toMatchObject({
      correct: 1,
      strictCorrect: 1,
      incorrect: 1,
      errors: 1,
      errorRate: 0.5,
      avgTime: 3,
      avgTokens: 22.5,
      totalPromptTokens: 30,
      totalCompletionTokens: 15,
      judged: 1,
      reasoning: 1,
    });
  });
});

describe("runCoverage", () => {
  it("uses persisted benchmark size and caps coverage at 100 percent", () => {
    const summary = { benchmark_size: 10 } as AnalysisRunSummary;
    expect(runCoverage(4, summary)).toEqual({ total: 10, fraction: 0.4 });
    expect(runCoverage(12, summary)).toEqual({ total: 10, fraction: 1 });
  });
});
