import { ResourceCache } from "./resourceCache";
import type { AnalysisRunSummary, ResultDetail, SampleRow } from "./types";

// Evaluation data stays cached for the whole session. It is invalidated by
// mutations made through this UI, by finished runs and judge jobs, and by the
// manual refresh in the header (for changes made outside this browser tab).
export const resultsCache = new ResourceCache<"all", SampleRow[]>(1);
export const runsCache = new ResourceCache<"all", AnalysisRunSummary[]>(1);
export const runSamplesCache = new ResourceCache<number, SampleRow[]>(10);
export const detailCache = new ResourceCache<number, ResultDetail>(200);

const ALL_CACHES = [resultsCache, runsCache, runSamplesCache, detailCache];

/** Drop all cached evaluation data so every view reloads it from the database. */
export function refreshEvaluationData() {
  ALL_CACHES.forEach((cache) => cache.invalidate());
}

export function invalidateEvaluationData(url?: string) {
  if (url && !/^\/api\/(runs|results|judge-jobs)(\/|$|\?)/.test(url)) return;
  const review = url?.match(/^\/api\/results\/(\d+)\/review$/);
  if (!review) {
    refreshEvaluationData();
    return;
  }
  // A review changes one result. The reviewing view patches its run's samples
  // in place (runSamplesCache.update) to avoid reloading the whole run.
  detailCache.invalidate(Number(review[1]));
  resultsCache.invalidate();
  runsCache.invalidate();
}
