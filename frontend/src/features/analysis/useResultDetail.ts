import { useEffect, useState, useSyncExternalStore } from "react";
import { API } from "../../lib/api";
import { detailCache } from "../../lib/evaluationCache";
import { formatThrownError } from "../../lib/errors";
import { getJson } from "../../lib/http";
import type { ResultDetail } from "../../lib/types";

export function loadResultDetail(id: number) {
  return detailCache.load(id, () =>
    getJson<ResultDetail>(API.resultDetail(id), "Result detail could not be loaded")
  );
}

export function useResultDetail(id: number | null) {
  const revision = useSyncExternalStore(detailCache.subscribe, detailCache.getRevision);
  const [settled, setSettled] = useState<{
    id: number; revision: number; data: ResultDetail | null; error: string | null;
  } | null>(null);

  useEffect(() => {
    if (id == null) return;
    let active = true;
    // Share requests with prefetching. Cleanup ignores late responses without
    // cancelling a request another pane or the next selection may need.
    loadResultDetail(id).then(
      (data) => { if (active) setSettled({ id, revision, data, error: null }); },
      (error) => { if (active) setSettled({ id, revision, data: null, error: formatThrownError(error) }); }
    );
    return () => { active = false; };
  }, [id, revision]);

  const current = settled?.id === id && settled.revision === revision ? settled : null;
  const detail = id == null ? null : detailCache.peek(id) ?? current?.data ?? null;
  return { detail, loading: id != null && !detail && !current?.error, error: current?.error ?? null };
}

/** At most two speculative requests at a time; stop scheduling on navigation. */
export function prefetchResultDetails(ids: number[]) {
  const queue = [...new Set(ids)];
  let cancelled = false;
  async function worker() {
    while (!cancelled && queue.length) {
      const id = queue.shift()!;
      try { await loadResultDetail(id); } catch { /* Foreground loads report errors. */ }
    }
  }
  void worker();
  void worker();
  return () => { cancelled = true; };
}
