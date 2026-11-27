import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { API } from "../../lib/api";
import { postJson } from "../../lib/http";
import {
  DEFAULT_SEED,
  isPlainModulation,
  runVariants,
  selectionSeeds,
  sortSeeds,
  variantLabel,
  variantSeed,
  variantSeeds,
} from "../../lib/seeds";
import type {
  RecentRunOption,
  RunOptions,
  RunRequest,
  RunTemplateConfig,
} from "../../lib/types";
import { compatibleForBenchmarks } from "./compatibleModulations";
import { useRunStatus } from "./status/RunStatusContext";

export function useEvaluationRunState(options: RunOptions | null) {
  const navigate = useNavigate();
  const { refresh: refreshRunStatus } = useRunStatus();
  const [submitErr, setSubmitErr] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [provider, setProvider] = useState("");
  const [models, setModels] = useState<string[]>([]);
  const [benchmarks, setBenchmarks] = useState<string[]>([]);
  const [modulations, setModulations] = useState<string[]>([]);
  const [seedSelection, setSeedSelection] = useState<number[]>([DEFAULT_SEED]);
  const [useLimit, setUseLimit] = useState(true);
  const [sampleStart, setSampleStart] = useState<number>(0);
  const [sampleEnd, setSampleEnd] = useState<number>(50);
  const [resumeRunId, setResumeRunId] = useState<string | null>(null);
  const [resumeBatchSize, setResumeBatchSize] = useState<number>(20);
  const [trackFormatErrors, setTrackFormatErrors] = useState(true);
  const [trackProviderErrors, setTrackProviderErrors] = useState(true);
  const [parallel, setParallel] = useState(false);
  const [parallelWorkers, setParallelWorkers] = useState(5);
  const [diagnosticCapture, setDiagnosticCapture] = useState(false);

  const providerModels =
    options?.providers.find((item) => item.name === provider)?.models ?? [];
  const recentRuns = options?.recent_runs ?? [];
  const selectedResumeRun = recentRuns.find((run) => String(run.run_id) === resumeRunId);

  // Seeds only matter for modulated variants. A selection that is no longer stored for
  // any selected variant falls back to the first available seed.
  const availableSeeds = selectionSeeds(options?.seeds, benchmarks, modulations);
  const seedsApply = modulations.some((modulation) => !isPlainModulation(modulation));
  const keptSeeds = seedSelection.filter((seed) => availableSeeds.includes(seed));
  const seeds = !seedsApply
    ? [DEFAULT_SEED]
    : keptSeeds.length || !availableSeeds.length
      ? sortSeeds(keptSeeds)
      : availableSeeds.slice(0, 1);
  const variants = runVariants(benchmarks, modulations, seeds);
  const missingVariants = variants.filter(
    ({ benchmark, modulation, seed }) =>
      !variantSeeds(options?.seeds, benchmark, modulation).includes(seed)
  );

  const resumeRunMatches =
    !selectedResumeRun ||
    (models.length === 1 &&
      variants.length === 1 &&
      models[0] === selectedResumeRun.model &&
      variants[0].benchmark === selectedResumeRun.benchmark &&
      variants[0].modulation === selectedResumeRun.modulation &&
      variants[0].seed ===
        variantSeed(selectedResumeRun.modulation, selectedResumeRun.seed ?? DEFAULT_SEED));

  const compatibleModulations = useMemo(
    () => compatibleForBenchmarks(benchmarks, options),
    [options, benchmarks]
  );

  function initializeFromOptions(nextOptions: RunOptions) {
    const firstProvider = nextOptions.providers[0];
    setProvider(firstProvider?.name ?? "");
    setModels([]);
    setBenchmarks([]);
    setModulations([]);
  }

  function updateBenchmarks(nextBenchmarks: string[]) {
    const nextCompatibleModulations = compatibleForBenchmarks(nextBenchmarks, options);
    setBenchmarks(nextBenchmarks);
    setModulations((current) => {
      return current.filter((item) => nextCompatibleModulations.includes(item));
    });
  }

  function selectCreatedModulation(nextBenchmarks: string[], modulation: string, seeds: number[]) {
    setBenchmarks(nextBenchmarks);
    setModulations([modulation]);
    setSeedSelection(seeds);
  }

  const templateConfig: RunTemplateConfig = {
    provider,
    models,
    benchmarks,
    modulations,
    seeds,
    max_samples: null,
    sample_start: sampleStart,
    sample_end: useLimit ? sampleEnd : null,
    track_format_errors: true,
    track_provider_errors: true,
    parallel: provider === "openrouter" && parallel,
    parallel_workers: parallelWorkers,
    diagnostic_capture: diagnosticCapture,
  };
  const request: RunRequest = {
    ...templateConfig,
    resume_run_id:
      selectedResumeRun && resumeRunMatches ? selectedResumeRun.run_id : null,
  };

  const problems: string[] = [];
  if (!provider) problems.push("Select a provider.");
  if (!models.length) problems.push("Select at least one model.");
  const unavailableModels = models.filter((model) => !providerModels.includes(model));
  if (provider && unavailableModels.length) {
    problems.push(`Selected model is not available for ${provider}: ${unavailableModels.join(", ")}.`);
  }
  if (!benchmarks.length) problems.push("Select at least one benchmark.");
  if (!modulations.length) problems.push("Select at least one compatible modulation.");
  if (seedsApply && !seeds.length) problems.push("Select at least one seed.");
  if (missingVariants.length) {
    const shown = missingVariants
      .slice(0, 3)
      .map(({ benchmark, modulation, seed }) => variantLabel(benchmark, modulation, seed));
    const more = missingVariants.length > 3 ? ` and ${missingVariants.length - 3} more` : "";
    problems.push(`Not created yet: ${shown.join(", ")}${more}.`);
  }
  if (selectedResumeRun && !resumeRunMatches) {
    problems.push(
      "Selected previous run must match exactly one model, benchmark, modulation, and seed."
    );
  }
  if (sampleStart < 0) problems.push("Start index must be zero or greater.");
  if (useLimit && sampleEnd <= sampleStart) problems.push("End index must be greater than start index.");

  const combinations = models.length * variants.length;
  const judgeCombos = variants.flatMap(({ benchmark, modulation, seed }) => {
    const judge = options?.judges?.[benchmark]?.[modulation];
    if (!judge?.enabled) return [];
    return [{ benchmark, modulation, seed, judge }];
  });
  const judgeLabels = [
    ...new Set(
      judgeCombos.map(({ judge }) => `${judge.provider ?? "unknown"}/${judge.model ?? "unknown"}`)
    ),
  ];
  const selectedSamples = useLimit ? Math.max(sampleEnd - sampleStart, 0) : null;
  const modelCalls = selectedSamples !== null ? combinations * selectedSamples : null;
  const judgeCalls = selectedSamples !== null ? judgeCombos.length * models.length * selectedSamples : null;
  const calls = modelCalls !== null && judgeCalls !== null ? modelCalls + judgeCalls : null;

  function providerForModel(model: string) {
    return options?.providers.find((item) => item.models.includes(model));
  }

  function applyResumeRun(runId: string | null) {
    setResumeRunId(runId);
    if (!runId || !options) return;

    const run = recentRuns.find((item) => String(item.run_id) === runId);
    if (!run) return;

    const matchingProvider = providerForModel(run.model);
    if (matchingProvider) setProvider(matchingProvider.name);
    setModels([run.model]);
    updateBenchmarks([run.benchmark]);
    setModulations([run.modulation]);
    setSeedSelection([run.seed ?? DEFAULT_SEED]);
    setUseLimit(true);
    setSampleStart(run.next_start);
    setSampleEnd(nextSampleEnd(run, resumeBatchSize));
  }

  function applyTemplate(config: RunTemplateConfig) {
    setResumeRunId(null);
    setProvider(config.provider);
    setModels(config.models);
    setBenchmarks(config.benchmarks);
    setModulations(config.modulations);
    setSeedSelection(config.seeds?.length ? config.seeds : [DEFAULT_SEED]);
    setSampleStart(config.sample_start);
    setUseLimit(config.sample_end !== null);
    if (config.sample_end !== null) setSampleEnd(config.sample_end);
    setParallel(config.parallel);
    setParallelWorkers(config.parallel_workers);
    setDiagnosticCapture(config.diagnostic_capture ?? false);
  }

  function updateResumeBatchSize(value: number) {
    const next = Math.max(1, value);
    setResumeBatchSize(next);
    if (!selectedResumeRun) return;
    setSampleEnd(nextSampleEnd(selectedResumeRun, next));
  }

  async function submit() {
    setSubmitting(true);
    setSubmitErr(null);
    try {
      await postJson<unknown>(API.runs, request, "Run could not be submitted");
      await refreshRunStatus();
      navigate("/status");
    } catch (error) {
      setSubmitErr(String(error));
    } finally {
      setSubmitting(false);
    }
  }

  /** Number of model calls per sample for a subset of the selected modulations. */
  function combinationsFor(selected: string[]) {
    return models.length * runVariants(benchmarks, selected, seeds).length;
  }

  return {
    applyResumeRun,
    applyTemplate,
    availableSeeds,
    benchmarks,
    combinationsFor,
    calls,
    combinations,
    compatibleModulations,
    diagnosticCapture,
    initializeFromOptions,
    judgeCalls,
    judgeCombos,
    judgeLabels,
    modelCalls,
    models,
    modulations,
    parallel,
    parallelWorkers,
    problems,
    provider,
    providerModels,
    recentRuns,
    resumeBatchSize,
    resumeRunId,
    sampleEnd,
    sampleStart,
    seeds,
    seedsApply,
    selectedResumeRun,
    selectedSamples,
    selectCreatedModulation,
    setBenchmarks: updateBenchmarks,
    setDiagnosticCapture,
    setModels,
    setModulations,
    setParallel,
    setParallelWorkers,
    setProvider,
    setSeeds: setSeedSelection,
    setSampleEnd,
    setSampleStart,
    setTrackFormatErrors,
    setTrackProviderErrors,
    setUseLimit,
    submit,
    submitErr,
    submitting,
    templateConfig,
    trackFormatErrors,
    trackProviderErrors,
    updateResumeBatchSize,
    useLimit,
  };
}

function nextSampleEnd(run: RecentRunOption, batchSize: number) {
  return run.benchmark_total === null
    ? run.next_start + batchSize
    : Math.min(run.next_start + batchSize, run.benchmark_total);
}
