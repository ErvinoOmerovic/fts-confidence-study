import { afterEach, describe, expect, it, vi } from "vitest";
import { loadAllRunSamples, loadAllRuns, loadAllSamples } from "./loader";
import { refreshEvaluationData, resultsCache } from "./evaluationCache";

afterEach(() => {
  vi.unstubAllGlobals();
  refreshEvaluationData();
});

describe("loadAllSamples", () => {
  it("shares concurrent loads and reuses completed results until invalidated", async () => {
    const fetchMock = vi.fn(async () => new Response(JSON.stringify([{ result_id: 1 }])));
    vi.stubGlobal("fetch", fetchMock);
    const [first, second] = await Promise.all([loadAllSamples(), loadAllSamples()]);
    expect(first).toBe(second);
    expect(await loadAllSamples()).toBe(first);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    resultsCache.invalidate();
    await loadAllSamples();
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
  it("loads every result page", async () => {
    const fetchMock = vi.fn(async (input: string | URL | Request) => {
      const url = String(input);
      const offset = Number(new URL(url, "http://localhost").searchParams.get("offset"));
      const length = offset === 0 ? 5000 : 2;
      return new Response(JSON.stringify(Array.from({ length }, (_, index) => ({ index }))));
    });
    vi.stubGlobal("fetch", fetchMock);

    const rows = await loadAllSamples();

    expect(rows).toHaveLength(5002);
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "/api/results?limit=5000&offset=0",
      { cache: "no-cache" }
    );
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/results?limit=5000&offset=5000",
      { cache: "no-cache" }
    );
  });

  it("caches the run list and each run's samples until refreshed", async () => {
    const fetchMock = vi.fn(async () => new Response(JSON.stringify([{ run_id: 1 }])));
    vi.stubGlobal("fetch", fetchMock);
    const runs = await loadAllRuns();
    expect(await loadAllRuns()).toBe(runs);
    const samples = await loadAllRunSamples(4);
    expect(await loadAllRunSamples(4)).toBe(samples);
    await loadAllRunSamples(5);
    expect(fetchMock).toHaveBeenCalledTimes(3);
    refreshEvaluationData();
    await Promise.all([loadAllRuns(), loadAllRunSamples(4)]);
    expect(fetchMock).toHaveBeenCalledTimes(5);
  });
});
