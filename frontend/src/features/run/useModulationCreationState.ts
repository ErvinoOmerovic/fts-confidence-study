import { useState, type Dispatch, type SetStateAction } from "react";
import { API } from "../../lib/api";
import { postJson } from "../../lib/http";
import { invalidateModulationDefinitions } from "../../lib/modulationDefinitions";
import {
  DEFAULT_SEED,
  parseSeeds,
  sortSeeds,
  variantLabel,
  variantSeed,
  variantSeeds,
} from "../../lib/seeds";
import type {
  CreateModulationDefinitionResponse,
  CreateModulationsRequest,
  CreateModulationsResponse,
  RunOptions,
} from "../../lib/types";

export function useModulationCreationState({
  options,
  setOptions,
  onCreatedModulation,
}: {
  options: RunOptions | null;
  setOptions: Dispatch<SetStateAction<RunOptions | null>>;
  onCreatedModulation: (benchmarks: string[], modulation: string, seeds: number[]) => void;
}) {
  const [modulationBenchmarks, setModulationBenchmarks] = useState<string[]>([]);
  const [modulationSteps, setModulationSteps] = useState<string[]>([]);
  const [modulationSeedsText, setModulationSeedsText] = useState(String(DEFAULT_SEED));
  const [creatingModulations, setCreatingModulations] = useState(false);
  const [createErr, setCreateErr] = useState<string | null>(null);
  const [createMsg, setCreateMsg] = useState<string | null>(null);
  const [definitionName, setDefinitionName] = useState("");
  const [definitionSystemText, setDefinitionSystemText] = useState("");
  const [overwriteDefinition, setOverwriteDefinition] = useState(false);
  const [editingDefinitionName, setEditingDefinitionName] = useState<string | null>(null);
  const [creatingDefinition, setCreatingDefinition] = useState(false);

  const modulationDefinitions = options?.modulation_definitions ?? [];
  const modulationDefinitionDetails = options?.modulation_definition_details ?? [];
  const modulationBenchmarkOptions = Object.keys(options?.benchmarks ?? {}).filter((benchmark) =>
    options?.benchmarks[benchmark]?.includes("plain")
  );
  const newModulationName = modulationSteps.join("_");
  const modulationSeeds = parseSeeds(modulationSeedsText);
  // seeds of the variants that will be created; plain variants only exist for the default seed
  const createdSeeds =
    newModulationName && modulationSeeds
      ? sortSeeds(modulationSeeds.map((seed) => variantSeed(newModulationName, seed)))
      : [];
  const normalizedDefinitionName = definitionName.trim();
  const definitionAlreadyExists = modulationDefinitions.includes(normalizedDefinitionName);
  const existingVariants = modulationBenchmarks.flatMap((benchmark) => {
    if (!options?.benchmarks[benchmark]?.includes(newModulationName)) return [];
    const stored = variantSeeds(options.seeds, benchmark, newModulationName);
    return createdSeeds
      .filter((seed) => stored.includes(seed))
      .map((seed) => variantLabel(benchmark, newModulationName, seed));
  });

  function initializeFromOptions(nextOptions: RunOptions) {
    const firstBenchmark = Object.keys(nextOptions.benchmarks).find((benchmark) =>
      nextOptions.benchmarks[benchmark]?.includes("plain")
    );
    setModulationBenchmarks(firstBenchmark ? [firstBenchmark] : []);
    setModulationSteps(nextOptions.modulation_definitions?.slice(0, 1) ?? []);
  }

  const creationProblems: string[] = [];
  if (!modulationBenchmarks.length) creationProblems.push("Select at least one benchmark.");
  if (!modulationSteps.length) creationProblems.push("Select at least one modulation.");
  if (modulationSeeds === null) creationProblems.push("Enter at least one integer seed.");

  const definitionProblems: string[] = [];
  if (!normalizedDefinitionName) definitionProblems.push("Enter a modulation name.");
  if (normalizedDefinitionName.includes("_")) definitionProblems.push("Use hyphens instead of underscores in the name.");
  if (normalizedDefinitionName && !/^[A-Za-z0-9-]+$/.test(normalizedDefinitionName)) {
    definitionProblems.push("Use only letters, numbers, and hyphens in the name.");
  }
  if (normalizedDefinitionName === "plain") definitionProblems.push("'plain' is reserved.");
  if (definitionAlreadyExists && !overwriteDefinition) {
    definitionProblems.push("That modulation definition already exists.");
  }
  if (!definitionSystemText.trim()) definitionProblems.push("Enter system prompt text.");

  function editDefinition(definition: (typeof modulationDefinitionDetails)[number]) {
    if (!definition.custom || definition.system_text === null) return;
    setEditingDefinitionName(definition.name);
    setDefinitionName(definition.name);
    setDefinitionSystemText(definition.system_text);
    setOverwriteDefinition(true);
    setCreateErr(null);
    setCreateMsg(null);
  }

  function cancelDefinitionEdit() {
    setEditingDefinitionName(null);
    setDefinitionName("");
    setDefinitionSystemText("");
    setOverwriteDefinition(false);
  }

  async function createDefinition() {
    setCreatingDefinition(true);
    setCreateErr(null);
    setCreateMsg(null);
    try {
      const result = await postJson<CreateModulationDefinitionResponse>(
        API.createModulationDefinition,
        {
          name: normalizedDefinitionName,
          system_text: definitionSystemText,
          overwrite: overwriteDefinition,
        },
        "Modulation definition could not be created"
      );
      setOptions((current) => current ? {
        ...current,
        modulation_definitions: result.modulation_definitions,
        modulation_definition_details: result.modulation_definition_details,
      } : current);
      invalidateModulationDefinitions();
      setModulationSteps([result.definition.name]);
      setCreateMsg(
        editingDefinitionName
          ? `${result.definition.name} definition updated. Existing variants were kept unchanged.`
          : `${result.definition.name} definition saved.`
      );
      cancelDefinitionEdit();
    } catch (error) {
      setCreateErr(String(error));
    } finally {
      setCreatingDefinition(false);
    }
  }

  async function createModulations(overwrite = false) {
    if (modulationSeeds === null) return;
    setCreatingModulations(true);
    setCreateErr(null);
    setCreateMsg(null);
    try {
      const request: CreateModulationsRequest = {
        benchmarks: modulationBenchmarks,
        steps: modulationSteps,
        overwrite,
        seeds: modulationSeeds,
      };
      const result = await postJson<CreateModulationsResponse>(
        API.createModulations,
        request,
        "Modulations could not be created"
      );
      setOptions((current) =>
        current ? { ...current, benchmarks: result.benchmarks, seeds: result.seeds } : current
      );
      onCreatedModulation(modulationBenchmarks, result.name, createdSeeds);
      const created = result.created.length ? `${result.created.length} created` : "none created";
      const skipped = result.skipped.length ? `, ${result.skipped.length} skipped` : "";
      setCreateMsg(`${result.name}: ${created}${skipped}.`);
    } catch (error) {
      setCreateErr(String(error));
    } finally {
      setCreatingModulations(false);
    }
  }

  return {
    cancelDefinitionEdit,
    createDefinition,
    createErr,
    createModulations,
    createMsg,
    creatingDefinition,
    creatingModulations,
    creationProblems,
    definitionName,
    definitionProblems,
    definitionSystemText,
    editingDefinitionName,
    editDefinition,
    existingVariants,
    initializeFromOptions,
    modulationBenchmarkOptions,
    modulationBenchmarks,
    modulationDefinitionDetails,
    modulationSeeds,
    modulationSeedsText,
    modulationSteps,
    newModulationName,
    overwriteDefinition,
    setDefinitionName,
    setDefinitionSystemText,
    setModulationBenchmarks,
    setModulationSeedsText,
    setModulationSteps,
    setOverwriteDefinition,
  };
}
