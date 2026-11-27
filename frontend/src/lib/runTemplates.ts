import { useCallback, useEffect, useState } from "react";
import { API } from "./api";
import { deleteJson, getJson, postJson } from "./http";
import type { RunTemplate, RunTemplateConfig } from "./types";

export function useRunTemplates() {
  const [templates, setTemplates] = useState<RunTemplate[]>([]);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    try {
      setTemplates(await getJson<RunTemplate[]>(API.runTemplates, "Templates could not be loaded"));
      setError(null);
    } catch (loadError) {
      setError(String(loadError));
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  async function saveTemplate(name: string, config: RunTemplateConfig) {
    const created = await postJson<RunTemplate>(
      API.runTemplates,
      { name, config },
      "Template could not be saved"
    );
    await reload();
    return created;
  }

  async function deleteTemplate(templateId: number) {
    await deleteJson<unknown>(API.runTemplate(templateId), "Template could not be deleted");
    await reload();
  }

  return { templates, error, saveTemplate, deleteTemplate };
}

/** Whether two configurations would start the same run, ignoring key order. */
export function sameRunConfig(left: RunTemplateConfig, right: RunTemplateConfig): boolean {
  const normalize = (config: RunTemplateConfig) =>
    JSON.stringify(Object.entries(config).sort(([a], [b]) => a.localeCompare(b)));
  return normalize(left) === normalize(right);
}
