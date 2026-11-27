import { useCallback, useEffect, useState } from "react";
import { API } from "../../../lib/api";
import { deleteJson, getJson, patchJson, postJson } from "../../../lib/http";
import type { RunChain } from "../../../lib/types";
import { useAsyncPolling } from "../../../lib/useAsyncPolling";
import { useRunStatus } from "../status/RunStatusContext";
import { isChainActive, type StepDraft } from "./chainSteps";

export function useRunChains() {
  const { refresh: refreshRunStatus } = useRunStatus();
  const [chains, setChains] = useState<RunChain[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    try {
      setChains(await getJson<RunChain[]>(API.runChains, "Chains could not be loaded"));
      setError(null);
    } catch (loadError) {
      setError(String(loadError));
    } finally {
      setLoaded(true);
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);
  useAsyncPolling(reload, { enabled: chains.some(isChainActive), intervalMs: 3000 });

  function replaceChain(chain: RunChain) {
    setChains((current) => current.map((item) => (item.id === chain.id ? chain : item)));
  }

  async function perform<T>(action: () => Promise<T>): Promise<T | null> {
    setError(null);
    try {
      return await action();
    } catch (actionError) {
      setError(String(actionError));
      return null;
    }
  }

  function createChain(name: string) {
    return perform(async () => {
      const created = await postJson<RunChain>(API.runChains, { name }, "Chain could not be created");
      setChains((current) => [created, ...current]);
      return created;
    });
  }

  function updateSteps(chainId: number, steps: StepDraft[]) {
    return perform(async () =>
      replaceChain(
        await patchJson<RunChain>(API.runChain(chainId), { steps }, "Chain could not be saved")
      )
    );
  }

  function deleteChain(chainId: number) {
    return perform(async () => {
      await deleteJson<unknown>(API.runChain(chainId), "Chain could not be deleted");
      setChains((current) => current.filter((item) => item.id !== chainId));
    });
  }

  function startChain(chainId: number) {
    return perform(async () => {
      replaceChain(
        await postJson<RunChain>(API.startRunChain(chainId), {}, "Chain could not be started")
      );
      await refreshRunStatus();
    });
  }

  return { chains, loaded, error, createChain, updateSteps, deleteChain, startChain };
}
