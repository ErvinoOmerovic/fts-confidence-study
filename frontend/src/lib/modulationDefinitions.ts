import { useEffect, useState, useSyncExternalStore } from "react";
import { API } from "./api";
import { getJson } from "./http";
import { groupRunModulations, type ModulationGroup } from "./modulationGroups";
import { ResourceCache } from "./resourceCache";
import type { ModulationDefinitionOption } from "./types";

// Definitions only change when one is created or edited in this UI, so they are
// loaded once per session and invalidated by the creation flow.
const definitionsCache = new ResourceCache<"all", ModulationDefinitionOption[]>(1);

export function invalidateModulationDefinitions() {
  definitionsCache.invalidate();
}

export function useModulationDefinitions(): ModulationDefinitionOption[] {
  const revision = useSyncExternalStore(definitionsCache.subscribe, definitionsCache.getRevision);
  const [definitions, setDefinitions] = useState<ModulationDefinitionOption[]>(
    () => definitionsCache.peek("all") ?? []
  );

  useEffect(() => {
    let active = true;
    definitionsCache
      .load("all", () =>
        getJson<ModulationDefinitionOption[]>(
          API.modulationDefinitions,
          "Modulation definitions could not be loaded"
        )
      )
      .then((next) => {
        if (active) setDefinitions(next);
      })
      // Without definitions every modulation is still selectable, just grouped under "Other".
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, [revision]);

  return definitions;
}

/** Groups the given modulation names by their definition's category. */
export function useModulationGroups(names: string[]): ModulationGroup[] {
  return groupRunModulations(names, useModulationDefinitions());
}
