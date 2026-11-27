import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Alert, Container, Stack } from "@mantine/core";
import { EvaluationTabContent, type RunMode } from "./panels/EvaluationTabContent";
import { PageHeader } from "../../components/PageHeader";
import { sameRunConfig, useRunTemplates } from "../../lib/runTemplates";
import type { RunTemplate } from "../../lib/types";
import { describeSelection } from "./chain/chainSteps";
import { RunChainPanel } from "./chain/RunChainPanel";
import { RunTemplateControls } from "./components/RunTemplateControls";
import { useRunPageState } from "./useRunPageState";

export function RunPage() {
  const {
    availableSeeds,
    benchmarks,
    calls,
    combinationsFor,
    combinations,
    compatibleModulations,
    diagnosticCapture,
    judgeCalls,
    judgeCombos,
    judgeLabels,
    loadErr,
    modelCalls,
    models,
    modulations,
    options,
    parallel,
    parallelWorkers,
    problems,
    provider,
    providerModels,
    recentRuns,
    resumeRunId,
    sampleEnd,
    sampleStart,
    seeds,
    seedsApply,
    selectedResumeRun,
    selectedSamples,
    setBenchmarks,
    setDiagnosticCapture,
    setModels,
    setModulations,
    setParallel,
    setParallelWorkers,
    setProvider,
    setSeeds,
    setUseLimit,
    submit,
    submitErr,
    submitting,
    useLimit,
    applyResumeRun,
    applyTemplate,
    templateConfig,
    setSampleEnd,
    setSampleStart,
  } = useRunPageState();
  const [searchParams, setSearchParams] = useSearchParams();
  const runMode: RunMode = searchParams.get("mode") === "chain" ? "chain" : "single";
  const { templates, error: templatesError, saveTemplate, deleteTemplate } = useRunTemplates();
  const [activeTemplate, setActiveTemplate] = useState<RunTemplate | null>(null);
  const [templateErr, setTemplateErr] = useState<string | null>(null);
  const selectionMatchesTemplate =
    activeTemplate !== null && sameRunConfig(activeTemplate.config, templateConfig);
  const currentStep =
    problems.length === 0
      ? {
          label: selectionMatchesTemplate ? activeTemplate.name : describeSelection(templateConfig),
          config: templateConfig,
        }
      : null;

  function loadTemplate(template: RunTemplate) {
    applyTemplate(template.config);
    setActiveTemplate(template);
  }

  async function saveCurrentAsTemplate(name: string) {
    setActiveTemplate(await saveTemplate(name, templateConfig));
  }

  async function removeTemplate(templateId: number) {
    setTemplateErr(null);
    try {
      await deleteTemplate(templateId);
      if (activeTemplate?.id === templateId) setActiveTemplate(null);
    } catch (deleteError) {
      setTemplateErr(String(deleteError));
    }
  }

  return (
    <Container size="xl" py="md">
      <Stack gap="md">
        <PageHeader
          title="New evaluation"
          subtitle="Configure a controlled robustness run across models and modulations."
        />

        {loadErr && <Alert color="red">{loadErr}</Alert>}
        {submitErr && <Alert color="red">{submitErr}</Alert>}
        {(templatesError ?? templateErr) && (
          <Alert color="red">{templatesError ?? templateErr}</Alert>
        )}
        <EvaluationTabContent
          options={options}
          provider={provider}
          providerModels={providerModels}
          models={models}
          benchmarks={benchmarks}
          compatibleModulations={compatibleModulations}
          modulations={modulations}
          availableSeeds={availableSeeds}
          seeds={seeds}
          seedsApply={seedsApply}
          combinationsFor={combinationsFor}
          parallel={parallel}
          parallelWorkers={parallelWorkers}
          diagnosticCapture={diagnosticCapture}
          useLimit={useLimit}
          sampleStart={sampleStart}
          sampleEnd={sampleEnd}
          resumeRunId={resumeRunId}
          recentRuns={recentRuns}
          selectedResumeRun={selectedResumeRun}
          problems={problems}
          calls={calls}
          modelCalls={modelCalls}
          judgeCalls={judgeCalls}
          combinations={combinations}
          selectedSamples={selectedSamples}
          judgeCombos={judgeCombos}
          judgeLabels={judgeLabels}
          submitting={submitting}
          templateControls={
            <RunTemplateControls
              config={templateConfig}
              canSave={problems.length === 0}
              templates={templates}
              activeTemplate={activeTemplate}
              onApply={loadTemplate}
              onSave={saveCurrentAsTemplate}
              onDelete={removeTemplate}
            />
          }
          runMode={runMode}
          onRunModeChange={(mode) =>
            setSearchParams(mode === "chain" ? { mode } : {}, { replace: true })
          }
          chainPanel={<RunChainPanel templates={templates} currentStep={currentStep} />}
          onProviderChange={(value) => {
            const next = value ?? "";
            setProvider(next);
            setModels(options?.providers.find((item) => item.name === next)?.models.slice(0, 1) ?? []);
          }}
          onModelsChange={setModels}
          onBenchmarksChange={setBenchmarks}
          onModulationsChange={setModulations}
          onSeedsChange={setSeeds}
          onParallelChange={setParallel}
          onParallelWorkersChange={setParallelWorkers}
          onDiagnosticCaptureChange={setDiagnosticCapture}
          onUseLimitChange={setUseLimit}
          onSampleStartChange={setSampleStart}
          onSampleEndChange={setSampleEnd}
          onResumeRunChange={applyResumeRun}
          onSubmit={submit}
        />
      </Stack>
    </Container>
  );
}
