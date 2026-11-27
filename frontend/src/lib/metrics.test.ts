import { describe, expect, it } from "vitest";
import type { SampleRow } from "./types";
import { errorIntersection, perComboSummary, perRunGroupSummary, summaryKpis } from "./metrics";

function row(index: number, model: string, correct: boolean): SampleRow {
  return {
    result_id: index,
    index,
    question: `question-${index}`,
    truth: "answer",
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
    benchmark: "toy",
    modulation: "plain",
    model,
    run_id: 1,
  };
}

describe("errorIntersection", () => {
  it("aligns models by benchmark sample index", () => {
    const rows = [
      row(0, "model-a", false),
      row(1, "model-a", true),
      row(0, "model-b", false),
      row(1, "model-b", false),
    ];

    expect(errorIntersection(rows, "toy", "plain")).toEqual([
      { index: 0, truth: "answer", correctCount: 0, total: 2 },
    ]);
  });

  it("does not let repeated runs prevent a shared-error match", () => {
    const rows = [
      row(0, "model-a", false),
      { ...row(0, "model-a", false), run_id: 2 },
      row(0, "model-b", false),
    ];

    expect(errorIntersection(rows, "toy", "plain")).toHaveLength(1);
  });
});

describe("accuracy summaries", () => {
  it("keeps deterministic and adjudicated accuracy separate", () => {
    const rescued = {
      ...row(0, "model-a", true),
      deterministic_correct: false,
      judge_correct: true,
      judge_used: true,
      error_type: "answer_format",
    };
    const rejected = {
      ...row(1, "model-a", false),
      deterministic_correct: false,
      judge_correct: false,
      judge_used: true,
      error_type: "answer_format",
    };
    const unjudged = {
      ...row(2, "model-a", false),
      deterministic_correct: false,
      error_type: "answer_format",
    };
    const judgeFailed = {
      ...row(3, "model-a", false),
      deterministic_correct: false,
      judge_error: "unavailable",
      error_type: "answer_format",
    };

    expect(summaryKpis([rescued, rejected, unjudged, judgeFailed])).toMatchObject({
      accuracy: 0.25,
      strictAccuracy: 0,
      formatIssues: 4,
      formatAccepted: 1,
      formatRejected: 1,
      formatJudgeErrors: 1,
    });
    expect(perRunGroupSummary([rescued, rejected])[0]).toMatchObject({
      accuracy: 0.5,
      strictAccuracy: 0,
    });
  });
});

describe("seed averaging", () => {
  const seeded = (index: number, seed: number, correct: boolean, runId: number): SampleRow => ({
    ...row(index, "model-a", correct),
    modulation: "custom",
    seed,
    run_id: runId,
  });

  it("weights every seed equally and counts the seeds", () => {
    const rows = [
      seeded(0, 1, true, 1),
      seeded(0, 2, false, 2),
      seeded(1, 2, false, 2),
      seeded(2, 2, false, 2),
    ];

    expect(perComboSummary(rows)).toEqual([
      expect.objectContaining({ accuracy: 0.5, samples: 4, seeds: 2 }),
    ]);
  });

  it("groups the runs of all seeds of a combination", () => {
    const rows = [seeded(0, 1, true, 4), seeded(0, 2, false, 3), seeded(0, 2, true, 7)];

    expect(perRunGroupSummary(rows)).toEqual([
      expect.objectContaining({ runId: 3, runIds: [3, 4, 7], seeds: 2, accuracy: 0.75 }),
    ]);
  });

  it("treats rows without a seed as the default seed", () => {
    expect(perComboSummary([row(0, "model-a", true), row(1, "model-a", false)])[0].seeds).toBe(1);
  });
});
