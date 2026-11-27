import { useEffect, useRef } from "react";

interface AsyncPollingOptions {
  enabled: boolean;
  intervalMs: number;
}

/** Poll only after the previous request settles, avoiding overlapping requests. */
export function useAsyncPolling(
  poll: () => Promise<void>,
  { enabled, intervalMs }: AsyncPollingOptions
) {
  const pollRef = useRef(poll);

  useEffect(() => {
    pollRef.current = poll;
  }, [poll]);

  useEffect(() => {
    if (!enabled) return;
    let cancelled = false;
    let timer: number | undefined;
    const run = async () => {
      try {
        await pollRef.current();
      } finally {
        if (!cancelled) timer = window.setTimeout(() => void run(), intervalMs);
      }
    };
    timer = window.setTimeout(() => void run(), intervalMs);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [enabled, intervalMs]);
}
