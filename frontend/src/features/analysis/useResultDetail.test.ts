import { afterEach, describe, expect, it, vi } from "vitest";
import { detailCache, invalidateEvaluationData, resultsCache } from "../../lib/evaluationCache";
import { patchJson } from "../../lib/http";
import { loadResultDetail, prefetchResultDetails } from "./useResultDetail";

afterEach(() => {
  invalidateEvaluationData();
  vi.unstubAllGlobals();
});

describe("analysis detail loading", () => {
  it("shares speculative and foreground requests, and reuses visited samples", async () => {
    const fetchMock = vi.fn(async (url: string) =>
      new Response(JSON.stringify({ result_id: Number(url.split("/").pop()) }))
    );
    vi.stubGlobal("fetch", fetchMock);
    const stop = prefetchResultDetails([1, 2, 1]);
    const detail = await loadResultDetail(1);
    await loadResultDetail(2);
    expect(await loadResultDetail(1)).toBe(detail);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    stop();
  });

  it("invalidates reviewed data and Results while preserving neighbouring details", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify({ result_id: 1 }))));
    await loadResultDetail(1);
    await loadResultDetail(2);
    await resultsCache.load("all", async () => []);
    await patchJson("/api/results/1/review", { verdict: true }, "Review failed");
    expect(detailCache.peek(1)).toBeUndefined();
    expect(detailCache.peek(2)).toBeDefined();
    expect(resultsCache.peek("all")).toBeUndefined();
  });

  it("stops scheduling obsolete prefetches after navigation", async () => {
    const completions: (() => void)[] = [];
    const fetchMock = vi.fn(() => new Promise<Response>((resolve) => {
      completions.push(() => resolve(new Response(JSON.stringify({ result_id: 1 }))));
    }));
    vi.stubGlobal("fetch", fetchMock);
    const stop = prefetchResultDetails([1, 2, 3, 4]);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    stop();
    completions.forEach((complete) => complete());
    await Promise.all([loadResultDetail(1), loadResultDetail(2)]);
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
});
