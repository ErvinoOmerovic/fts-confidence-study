import { Alert, Container, Grid, Stack } from "@mantine/core";
import { IconArrowsDiff } from "@tabler/icons-react";
import { EmptyState } from "../../components/EmptyState";
import { PageHeader } from "../../components/PageHeader";
import { useMemo } from "react";
import { useChatStream } from "../../lib/chatStream";
import { variantSeeds } from "../../lib/seeds";
import type { ChatRunRequest } from "../../lib/types";
import { firstSeed } from "./chatForm";
import { AnswerPanel } from "./components/AnswerPanel";
import { ContextCard } from "./components/ContextCard";
import { PromptPanel } from "./components/PromptPanel";
import { RunSetupCard } from "./components/RunSetupCard";
import { useChatSamples } from "./useChatSamples";

export function ChatPage() {
  const {
    options,
    samples,
    form,
    dispatchForm,
    selectedSampleRef,
    referenceEditedRef,
    loadError,
    sampleError,
    selectSample,
    clearSelectedSample,
    markReferenceEdited,
  } = useChatSamples();

  const { state, start, stop, reset } = useChatStream();

  const providerModels =
    uniqueOptions(options?.providers.find((item) => item.name === form.provider)?.models ?? []);
  const compatibleModulations = form.benchmark
    ? options?.modulations_by_benchmark[form.benchmark] ?? []
    : [];
  const seeds = variantSeeds(options?.seeds, form.benchmark, form.modulation);
  const modelLabel =
    form.provider && form.model ? `${form.provider} / ${form.model}` : "No model selected";

  const canRun = useMemo(
    () =>
      Boolean(
        form.provider &&
          form.model &&
          form.promptLeft.trim() &&
          form.promptRight.trim() &&
          !state.running
      ),
    [form.model, form.promptLeft, form.promptRight, form.provider, state.running]
  );
  const runHelp = !form.provider || !form.model
    ? "Choose a provider and model to continue."
    : !form.promptLeft.trim() || !form.promptRight.trim()
      ? "Choose a sample or provide both prompts to continue."
      : null;

  async function runChat() {
    if (!canRun) return;
    reset();
    const selectedSample = selectedSampleRef.current;
    const request: ChatRunRequest = {
      provider: form.provider,
      model: form.model,
      benchmark: selectedSample ? form.benchmark : null,
      sample_index: selectedSample ? selectedSample.index : null,
      comparison_modulation: form.modulation || "plain",
      seed: form.seed,
      question: form.promptLeft,
      modulated_question: form.promptRight,
      reference_answer:
        selectedSample && !referenceEditedRef.current ? null : form.referenceAnswer || null,
      system_prompt: null,
      system_prompt_left: form.systemPromptLeft || null,
      system_prompt_right: form.systemPromptRight || null,
      temperature: typeof form.temperature === "number" ? form.temperature : null,
      max_tokens: null,
    };
    await start(request);
  }

  return (
    <Container size="xl" py="md" className="prism-chat-page">
      <Stack gap="md">
        <PageHeader
          title="Compare prompts"
          subtitle="Run one model against an original and systematically modulated prompt."
        />

        {loadError && <Alert color="red">{loadError}</Alert>}
        {sampleError && <Alert color="red">{sampleError}</Alert>}
        {state.error && <Alert color="red">{state.error}</Alert>}

        <RunSetupCard
          options={options}
          provider={form.provider}
          providerModels={providerModels}
          model={form.model}
          temperature={form.temperature}
          benchmark={form.benchmark}
          compatibleModulations={compatibleModulations}
          modulation={form.modulation}
          seeds={seeds}
          seed={form.seed}
          samples={samples}
          selectedSampleIndex={form.selectedSampleIndex}
          canRun={canRun}
          running={state.running}
          runHelp={runHelp}
          onProviderChange={(value) => {
            const next = value ?? "";
            const nextModels = uniqueOptions(
              options?.providers.find((item) => item.name === next)?.models ?? []
            );
            dispatchForm({
              type: "providerChanged",
              provider: next,
              model: nextModels[0] ?? "",
            });
          }}
          onModelChange={(value) => dispatchForm({ type: "modelChanged", model: value ?? "" })}
          onTemperatureChange={(temperature) =>
            dispatchForm({ type: "temperatureChanged", temperature })
          }
          onBenchmarkChange={(value) => {
            const benchmark = value ?? "";
            const modulation = options?.modulations_by_benchmark[benchmark]?.[0] ?? "";
            clearSelectedSample();
            dispatchForm({
              type: "benchmarkChanged",
              benchmark,
              modulation,
              seed: firstSeed(options, benchmark, modulation),
            });
          }}
          onModulationChange={(value) => {
            const modulation = value ?? "";
            clearSelectedSample();
            dispatchForm({
              type: "modulationChanged",
              modulation,
              seed: firstSeed(options, form.benchmark, modulation),
            });
          }}
          onSeedChange={(seed) => {
            clearSelectedSample();
            dispatchForm({ type: "seedChanged", seed });
          }}
          onSampleChange={selectSample}
          onRun={runChat}
          onStop={stop}
        />

        <Grid gutter="md">
          <Grid.Col span={{ base: 12, md: 6 }}>
            <PromptPanel
              title="Original prompt"
              badge="Baseline"
              value={form.promptLeft}
              onChange={(promptLeft) => dispatchForm({ type: "promptLeftChanged", promptLeft })}
              onSubmitShortcut={runChat}
            />
          </Grid.Col>
          <Grid.Col span={{ base: 12, md: 6 }}>
            <PromptPanel
              title="Modulated prompt"
              badge={form.modulation || "Modulation"}
              value={form.promptRight}
              onChange={(promptRight) =>
                dispatchForm({ type: "promptRightChanged", promptRight })
              }
              onSubmitShortcut={runChat}
            />
          </Grid.Col>
        </Grid>

        <ContextCard
          systemPromptLeft={form.systemPromptLeft}
          systemPromptRight={form.systemPromptRight}
          referenceAnswer={form.referenceAnswer}
          onSystemPromptLeftChange={(systemPromptLeft) =>
            dispatchForm({ type: "systemPromptLeftChanged", systemPromptLeft })
          }
          onSystemPromptRightChange={(systemPromptRight) =>
            dispatchForm({ type: "systemPromptRightChanged", systemPromptRight })
          }
          onReferenceAnswerChange={(value) => {
            dispatchForm({ type: "referenceAnswerChanged", referenceAnswer: value });
            markReferenceEdited();
          }}
        />

        {state.left.status === "idle" && state.right.status === "idle" ? (
          <EmptyState
            icon={IconArrowsDiff}
            title="Comparison output will appear here"
            body="Choose a sample or enter both prompts, then compare the responses."
            color="prism"
          />
        ) : (
          <Grid gutter="md" className="prism-comparison-spine">
            <Grid.Col span={{ base: 12, md: 6 }}>
              <AnswerPanel
                title="Original response"
                modelLabel={modelLabel}
                side={state.left}
                correct={state.evaluation?.left_correct ?? null}
              />
            </Grid.Col>
            <Grid.Col span={{ base: 12, md: 6 }}>
              <AnswerPanel
                title="Modulated response"
                modelLabel={modelLabel}
                side={state.right}
                correct={state.evaluation?.right_correct ?? null}
              />
            </Grid.Col>
          </Grid>
        )}

      </Stack>
    </Container>
  );
}

function uniqueOptions(values: string[]): string[] {
  return Array.from(new Set(values));
}
