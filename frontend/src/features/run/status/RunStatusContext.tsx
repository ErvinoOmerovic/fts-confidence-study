import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
} from "react";
import { API } from "../../../lib/api";
import { getJson } from "../../../lib/http";
import { invalidateEvaluationData } from "../../../lib/evaluationCache";
import type { RunStatusData } from "../../../lib/types";
import { runStatusPollDelay } from "./runStatusPolling";

interface RunStatusContextValue {
  status: RunStatusData | null;
  error: string | null;
  refresh: () => Promise<void>;
}

const RunStatusContext = createContext<RunStatusContextValue | null>(null);

export function RunStatusProvider({ children }: { children: React.ReactNode }) {
  const [status, setStatus] = useState<RunStatusData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const requestInFlight = useRef<Promise<void> | null>(null);
  const lastFinishedId = useRef<string | null | undefined>(undefined);

  const refresh = useCallback((): Promise<void> => {
    if (requestInFlight.current) return requestInFlight.current;

    const request = getJson<RunStatusData>(API.status, "Status could not be loaded")
      .then((data) => {
        const finishedId = data.last_finished?.job_id ?? null;
        if (lastFinishedId.current !== undefined && lastFinishedId.current !== finishedId) {
          invalidateEvaluationData();
        }
        lastFinishedId.current = finishedId;
        setStatus(data);
        setError(null);
      })
      .catch((requestError) => setError(String(requestError)))
      .finally(() => {
        if (requestInFlight.current === request) requestInFlight.current = null;
      });
    requestInFlight.current = request;
    return request;
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);
  useEffect(() => {
    let timer: number | undefined;

    const schedule = () => {
      window.clearTimeout(timer);
      const delay = runStatusPollDelay(status?.state, document.visibilityState);
      if (delay === null) return;
      timer = window.setTimeout(() => {
        void refresh();
        schedule();
      }, delay);
    };
    const handleVisibilityChange = () => {
      if (document.visibilityState === "visible") void refresh();
      schedule();
    };

    schedule();
    document.addEventListener("visibilitychange", handleVisibilityChange);
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener("visibilitychange", handleVisibilityChange);
    };
  }, [refresh, status?.state]);

  return (
    <RunStatusContext.Provider value={{ status, error, refresh }}>
      {children}
    </RunStatusContext.Provider>
  );
}

export function useRunStatus() {
  const value = useContext(RunStatusContext);
  if (!value) throw new Error("useRunStatus must be used within RunStatusProvider");
  return value;
}
