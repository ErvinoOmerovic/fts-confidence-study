import { afterEach, describe, expect, it } from "vitest";
import {
  detailCache,
  invalidateEvaluationData,
  refreshEvaluationData,
  resultsCache,
  runSamplesCache,
  runsCache,
} from "./evaluationCache";
import type { AnalysisRunSummary, ResultDetail, SampleRow } from "./types";

const rows = [] as SampleRow[];
const runs = [] as AnalysisRunSummary[];
const detail = {} as ResultDetail;

async function fillAll() {
  await resultsCache.load("all", async () => rows);
  await runsCache.load("all", async () => runs);
  await runSamplesCache.load(1, async () => rows);
  await detailCache.load(7, async () => detail);
  await detailCache.load(8, async () => detail);
}

afterEach(() => refreshEvaluationData());

describe("evaluation cache invalidation", () => {
  it("refresh clears every cache", async () => {
    await fillAll();
    refreshEvaluationData();
    expect(resultsCache.peek("all")).toBeUndefined();
    expect(runsCache.peek("all")).toBeUndefined();
    expect(runSamplesCache.peek(1)).toBeUndefined();
    expect(detailCache.peek(7)).toBeUndefined();
  });

  it("ignores mutations unrelated to evaluation data", async () => {
    await fillAll();
    invalidateEvaluationData("/api/modulations/create");
    expect(resultsCache.peek("all")).toBe(rows);
    expect(runSamplesCache.peek(1)).toBe(rows);
  });

  it("clears everything after run mutations", async () => {
    await fillAll();
    invalidateEvaluationData("/api/runs/3");
    expect(resultsCache.peek("all")).toBeUndefined();
    expect(runSamplesCache.peek(1)).toBeUndefined();
    expect(detailCache.peek(8)).toBeUndefined();
  });

  it("keeps run samples and unrelated details after a review", async () => {
    await fillAll();
    invalidateEvaluationData("/api/results/7/review");
    expect(resultsCache.peek("all")).toBeUndefined();
    expect(runsCache.peek("all")).toBeUndefined();
    expect(detailCache.peek(7)).toBeUndefined();
    expect(detailCache.peek(8)).toBe(detail);
    expect(runSamplesCache.peek(1)).toBe(rows);
  });
});
