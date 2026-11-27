import { describe, expect, it } from "vitest";
import type { ResultDetail, SampleRow } from "../../lib/types";
import { posthocJudgeCandidates } from "../judging/judgeCandidates";
import {
  filterRows,
  findComparableRow,
  orderRows,
  reasoningOutlierThreshold,
  withReview,
} from "./analysisRows";

function row(id: number, overrides: Partial<SampleRow> = {}): SampleRow {
  return {
    result_id: id,
    index: id,
    sample_index: id,
    question: `question ${id}`,
    truth: "truth",
    prediction: "prediction",
    correct: true,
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
    modulation: "plain",
    model: "model",
    run_id: 1,
    ...overrides,
  };
}

describe("analysis rows", () => {
  it("filters the supported investigation views", () => {
    const rows = [
      row(1, { correct: false }),
      row(2, { error_type: "provider_error" }),
      row(3, { judge_evaluation: "judged" }),
    ];
    expect(filterRows(rows, "failures", "", "either").map((item) => item.result_id)).toEqual([1, 3]);
    expect(filterRows(rows, "errors", "", "either").map((item) => item.result_id)).toEqual([2]);
    expect(filterRows(rows, "judge", "", "either").map((item) => item.result_id)).toEqual([3]);
  });

  it("selects and orders reasoning outliers", () => {
    const rows = Array.from({ length: 10 }, (_, index) => row(index + 1, { reasoning_tokens: index + 1 }));
    expect(reasoningOutlierThreshold(rows, "model")).toBe(9);
    expect(filterRows(rows, "reasoning", "", "model")).toHaveLength(2);
    expect(orderRows(rows, "tokens", 1, "model")[0]?.reasoning_tokens).toBe(10);
  });

  it("matches comparison rows by question before sample index", () => {
    const selected = row(1, { question: "same", sample_index: 4 });
    const byIndex = row(2, { question: "different", sample_index: 4 });
    const byQuestion = row(3, { question: "same", sample_index: 8 });
    expect(findComparableRow(selected, [byIndex, byQuestion], true)?.result_id).toBe(3);
  });

  it("separates unreviewed, confirmed, and corrected deterministic failures", () => {
    const pending = row(1, { correct: false, deterministic_correct: false });
    const confirmed = row(2, {
      correct: false,
      deterministic_correct: false,
      human_correct: false,
    });
    const corrected = row(3, {
      correct: true,
      deterministic_correct: false,
      human_correct: true,
    });
    const acceptedByJudge = row(4, {
      correct: true,
      deterministic_correct: false,
      judge_correct: true,
      judge_evaluation: "accepted",
    });
    const legacyJudgeReviewed = row(5, {
      correct: true,
      judge_used: true,
      judge_evaluation: "accepted before verdict layers were stored",
    });
    expect(filterRows(
      [pending, confirmed, corrected, acceptedByJudge, legacyJudgeReviewed],
      "failures",
      "",
      "either"
    )).toEqual([pending, acceptedByJudge, legacyJudgeReviewed]);
    expect(filterRows([pending, confirmed, corrected], "failures", "", "either", "confirmed"))
      .toEqual([confirmed]);
    expect(filterRows([pending, confirmed, corrected], "failures", "", "either", "corrected"))
      .toEqual([corrected]);
  });

  it("only offers unresolved, never-judged deterministic failures for post-hoc judging", () => {
    const candidate = row(1, { correct: false, deterministic_correct: false });
    const judged = row(2, {
      correct: false,
      deterministic_correct: false,
      judge_evaluation: "legacy judge output",
    });
    const reviewed = row(3, {
      correct: false,
      deterministic_correct: false,
      human_correct: false,
    });
    expect(posthocJudgeCandidates([candidate, judged, reviewed])).toEqual([candidate]);
  });
});

describe("withReview", () => {
  it("applies the saved verdict to the reviewed row only", () => {
    const rows = [row(1, { correct: false }), row(2, { correct: false })];
    const updated = {
      result_id: 2,
      correct: true,
      deterministic_correct: false,
      judge_correct: null,
      human_correct: true,
      human_reviewed_at: "2026-11-09T10:00:00Z",
    } as ResultDetail;
    const next = withReview(rows, updated);
    expect(next[0]).toBe(rows[0]);
    expect(next[1]).toMatchObject({ correct: true, human_correct: true, human_reviewed_at: "2026-11-09T10:00:00Z" });
    expect(rows[1].correct).toBe(false);
  });
});

