import { useCallback, useEffect, useState } from "react";
import { API } from "../../lib/api";
import { getJson } from "../../lib/http";
import type { RunOptions } from "../../lib/types";

export function useRunOptions() {
  const [options, setOptions] = useState<RunOptions | null>(null);
  const [loadErr, setLoadErr] = useState<string | null>(null);

  const loadOptions = useCallback(() => {
    getJson<RunOptions>(API.runOptions, "Run options could not be loaded")
      .then((j: RunOptions) => {
        setOptions(j);
      })
      .catch((e) => setLoadErr(String(e)));
  }, []);

  useEffect(loadOptions, [loadOptions]);

  return { options, setOptions, loadErr };
}
