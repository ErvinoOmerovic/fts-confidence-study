import {
  Accordion,
  Alert,
  Badge,
  Box,
  Button,
  Card,
  Divider,
  Grid,
  Group,
  MultiSelect,
  NumberInput,
  SegmentedControl,
  Select,
  Stack,
  Switch,
  Text,
  Title,
  Tooltip,
} from "@mantine/core";
import type { ReactNode } from "react";
import { IconPlayerPlay } from "@tabler/icons-react";
import { MAX_PARALLEL_WORKERS } from "../../../lib/evaluationConfig";
import { variantLabel } from "../../../lib/seeds";
import type { LLMJudgeOption, RecentRunOption, RunOptions } from "../../../lib/types";
import { ResumeRunSummary } from "../components/ResumeRunSummary";
import { DiagnosticPreviewButton } from "../components/DiagnosticPreviewModal";
import { ModulationGroupSelect } from "../../../components/ModulationGroupSelect";
import { useModulationGroups } from "../../../lib/modulationDefinitions";
import {
  bundleLabel,
  selectedBundles,
  type ModulationBundle,
} from "../../../lib/modulationGroups";

export type RunMode = "single" | "chain";

export function EvaluationTabContent({
  options,
  provider,
  providerModels,
  models,
  benchmarks,
  compatibleModulations,
  modulations,
  availableSeeds,
  seeds,
  seedsApply,
  combinationsFor,
  parallel,
  parallelWorkers,
  diagnosticCapture,
  useLimit,
  sampleStart,
  sampleEnd,
  resumeRunId,
  recentRuns,
  selectedResumeRun,
  problems,
  calls,
  modelCalls,
  judgeCalls,
  combinations,
  selectedSamples,
  judgeCombos,
  judgeLabels,
  submitting,
  templateControls,
  runMode,
  chainPanel,
  onRunModeChange,
  onProviderChange,
  onModelsChange,
  onBenchmarksChange,
  onModulationsChange,
  onSeedsChange,
  onParallelChange,
  onParallelWorkersChange,
  onDiagnosticCaptureChange,
  onUseLimitChange,
  onSampleStartChange,
  onSampleEndChange,
  onResumeRunChange,
  onSubmit,
}: {
  options: RunOptions | null;
  provider: string;
  providerModels: string[];
  models: string[];
  benchmarks: string[];
  compatibleModulations: string[];
  modulations: string[];
  availableSeeds: number[];
  seeds: number[];
  seedsApply: boolean;
  combinationsFor: (modulations: string[]) => number;
  parallel: boolean;
  parallelWorkers: number;
  diagnosticCapture: boolean;
  useLimit: boolean;
  sampleStart: number;
  sampleEnd: number;
  resumeRunId: string | null;
  recentRuns: RecentRunOption[];
  selectedResumeRun: RecentRunOption | undefined;
  problems: string[];
  calls: number | null;
  modelCalls: number | null;
  judgeCalls: number | null;
  combinations: number;
  selectedSamples: number | null;
  judgeCombos: { benchmark: string; modulation: string; seed: number; judge: LLMJudgeOption }[];
  judgeLabels: string[];
  submitting: boolean;
  templateControls?: ReactNode;
  runMode: RunMode;
  chainPanel: ReactNode;
  onRunModeChange: (mode: RunMode) => void;
  onProviderChange: (value: string | null) => void;
  onModelsChange: (value: string[]) => void;
  onBenchmarksChange: (value: string[]) => void;
  onModulationsChange: (value: string[]) => void;
  onSeedsChange: (value: number[]) => void;
  onParallelChange: (value: boolean) => void;
  onParallelWorkersChange: (value: number) => void;
  onDiagnosticCaptureChange: (value: boolean) => void;
  onUseLimitChange: (value: boolean) => void;
  onSampleStartChange: (value: number) => void;
  onSampleEndChange: (value: number) => void;
  onResumeRunChange: (value: string | null) => void;
  onSubmit: () => void;
}) {
  const modulationGroups = useModulationGroups([
    ...new Set([...compatibleModulations, ...modulations]),
  ]);

  return (
    <Stack gap="md">
      {options && (
        <Card p="md">
          <Group justify="space-between" mb="sm">
            <Title order={4}>1 · Selection</Title>
            {templateControls}
          </Group>
          <Grid gutter="sm">
            <Grid.Col span={{ base: 12, sm: 6, lg: 2 }}>
              <Select
                size="sm"
                label="Provider"
                data={options.providers.map((item) => item.name)}
                value={provider}
                onChange={onProviderChange}
              />
            </Grid.Col>
            <Grid.Col span={{ base: 12, sm: 6, lg: 3 }}>
              <MultiSelect size="sm" label="Models" data={providerModels} value={models} onChange={onModelsChange} searchable clearable />
            </Grid.Col>
            <Grid.Col span={{ base: 12, sm: 6, lg: 2 }}>
              <MultiSelect size="sm" label="Benchmarks" data={Object.keys(options.benchmarks)} value={benchmarks} onChange={onBenchmarksChange} searchable clearable />
            </Grid.Col>
            <Grid.Col span={{ base: 12, sm: 6, lg: 3 }}>
              <ModulationGroupSelect
                mode="bundles"
                size="sm"
                label="Modulations"
                groups={modulationGroups}
                value={modulations}
                onChange={onModulationsChange}
                nothingFound={
                  benchmarks.length === 0
                    ? "Select a benchmark first."
                    : "No modulation exists for all selected benchmarks."
                }
              />
            </Grid.Col>
            <Grid.Col span={{ base: 12, sm: 6, lg: 2 }}>
              <Tooltip
                label="Plain benchmarks don't depend on a seed."
                disabled={seedsApply || modulations.length === 0}
              >
                <MultiSelect
                  size="sm"
                  label="Seeds"
                  data={availableSeeds.map(String)}
                  value={seedsApply ? seeds.map(String) : []}
                  onChange={(value) => onSeedsChange(value.map(Number))}
                  disabled={!seedsApply}
                  placeholder={
                    seedsApply
                      ? "Select seeds"
                      : modulations.length
                        ? "Not needed for plain"
                        : "Select a modulation first"
                  }
                  nothingFoundMessage="No seed is stored for the selected modulations."
                />
              </Tooltip>
            </Grid.Col>
          </Grid>
        </Card>
      )}

      <Card p="md">
        <Title order={4} mb="sm">2 · Options</Title>
        <Grid gutter="md" align="flex-start">
          <Grid.Col span={{ base: 12, md: 7 }}>
            <SampleRangeInput
              sampleStart={sampleStart}
              sampleEnd={sampleEnd}
              useLimit={useLimit}
              onSampleStartChange={onSampleStartChange}
              onSampleEndChange={onSampleEndChange}
            />
          </Grid.Col>
          <Grid.Col span={{ base: 12, md: 5 }}>
            <Select
              size="sm"
              label="Continue from previous run"
              placeholder="Choose a completed run"
              value={resumeRunId}
              onChange={onResumeRunChange}
              clearable
              searchable
              data={recentRuns.map((run) => ({
                value: String(run.run_id),
                label: `#${run.run_id} · ${variantLabel(run.benchmark, run.modulation, run.seed)} · ${run.model} · next ${run.next_start}`,
              }))}
            />
          </Grid.Col>
        </Grid>
        <Group gap="lg" mt="xs" align="center" wrap="wrap" pb={5}>
          <Switch
            size="sm"
            label="Continue to the end of the benchmark"
            checked={!useLimit}
            onChange={(event) => onUseLimitChange(!event.currentTarget.checked)}
          />
          <Group gap="sm" align="center">
            <Tooltip
              label="Parallel evaluation is currently available only for OpenRouter."
              disabled={provider === "openrouter"}
            >
              <Switch
                size="sm"
                checked={parallel}
                disabled={provider !== "openrouter"}
                onChange={(event) => onParallelChange(event.currentTarget.checked)}
                label="Run samples in parallel"
              />
            </Tooltip>
            {parallel && provider === "openrouter" && (
              <NumberInput
                size="sm"
                label="Concurrent requests"
                min={1}
                max={MAX_PARALLEL_WORKERS}
                value={parallelWorkers}
                onChange={(value) => onParallelWorkersChange(Number(value) || 1)}
                clampBehavior="strict"
                w={165}
              />
            )}
          </Group>
          <Tooltip
            label={
              options?.diagnostics_logging_enabled
                ? "Capture diagnostics and persist them to the diagnostic log."
                : "Capture diagnostics for this session without persisting them."
            }
          >
            <Switch
              size="sm"
              label="Capture diagnostics"
              checked={diagnosticCapture}
              onChange={(event) => onDiagnosticCaptureChange(event.currentTarget.checked)}
            />
          </Tooltip>
        </Group>
        {selectedResumeRun && <ResumeRunSummary run={selectedResumeRun} />}
      </Card>

      {problems.length > 0 && (
        <Alert color="blue" variant="light" py="xs">
          <Group gap="xs">
            <Text fw={700} size="sm">Ready when you are</Text>
            <Text size="sm">{problems.join(" · ")}</Text>
          </Group>
        </Alert>
      )}

      <Card p="md">
        <Group justify="space-between" mb="sm">
          <Title order={4}>3 · Run</Title>
          <SegmentedControl
            size="xs"
            value={runMode}
            onChange={(value) => onRunModeChange(value as RunMode)}
            data={[
              { label: "Single run", value: "single" },
              { label: "Chain", value: "chain" },
            ]}
          />
        </Group>
        {runMode === "chain" ? (
          chainPanel
        ) : (
          <>
            <Grid gutter="sm" align="center">
              <Grid.Col span={{ base: 12, md: "auto" }}>
                <Group gap="sm" align="center" wrap="nowrap">
                  <Text fw={700} style={{ fontSize: 24, lineHeight: 1 }}>
                    {calls !== null ? calls.toLocaleString() : combinations.toLocaleString()}
                  </Text>
                  <Text size="xs" c="dimmed" maw={310}>
                    {calls !== null
                      ? `total calls (${modelCalls?.toLocaleString()} answer + ${judgeCalls?.toLocaleString()} judge)`
                      : "combinations; sample count depends on each benchmark"}
                  </Text>
                </Group>
              </Grid.Col>
              <Grid.Col span={{ base: 12, md: 4 }}>
                <Text size="xs" c="dimmed">
                  {selectedSamples !== null
                    ? `${selectedSamples.toLocaleString()} items per variant`
                    : `samples ${sampleStart.toLocaleString()}–end`}
                  {" · "}{provider || "No provider"}
                  {" · "}{parallel && provider === "openrouter" ? `${parallelWorkers} concurrent` : "Sequential"}
                  {" · "}Diagnostics {diagnosticCapture ? "on" : "off"}
                </Text>
              </Grid.Col>
              <Grid.Col span={{ base: 12, md: "content" }}>
                <Group gap="xs" justify="flex-end" wrap="nowrap">
                  <DiagnosticPreviewButton
                    enabled={Boolean(options)}
                    provider={provider}
                    model={models[0] ?? ""}
                    benchmark={benchmarks[0] ?? ""}
                    modulation={modulations[0] ?? ""}
                    seed={seeds[0]}
                    sampleIndex={sampleStart}
                  />
                  <Button
                    size="sm"
                    leftSection={<IconPlayerPlay size={17} />}
                    onClick={onSubmit}
                    disabled={problems.length > 0 || !options}
                    loading={submitting}
                  >
                    Start evaluation
                  </Button>
                </Group>
              </Grid.Col>
            </Grid>
            {modulations.length > 0 && (
              <ModulationBundleSummary
                bundles={selectedBundles(modulationGroups, modulations)}
                combinationsFor={combinationsFor}
                selectedSamples={selectedSamples}
              />
            )}
            {judgeCombos.length > 0 && (
              <>
                <Divider my="sm" />
                <Group gap="xs">
                <Text size="sm" c="dimmed">LLM judge:</Text>
                {judgeLabels.map((label) => (
                  <Badge key={label} variant="light" radius="sm">
                    {label}
                  </Badge>
                ))}
                <Text size="sm" c="dimmed">
                  on {judgeCombos.length} selected benchmark variant{judgeCombos.length === 1 ? "" : "s"}
                </Text>
                </Group>
              </>
            )}
          </>
        )}
      </Card>
    </Stack>
  );
}

function ModulationBundleSummary({
  bundles,
  combinationsFor,
  selectedSamples,
}: {
  bundles: ModulationBundle[];
  combinationsFor: (modulations: string[]) => number;
  selectedSamples: number | null;
}) {
  function callLabel(modulations: string[]) {
    const combinations = combinationsFor(modulations);
    return selectedSamples === null
      ? `${combinations} combinations`
      : `${(combinations * selectedSamples).toLocaleString()} answer calls`;
  }

  function bundleBadge(bundle: ModulationBundle) {
    return (
      <Group gap={5}>
        <Badge variant="light" radius="sm">{bundleLabel(bundle)}</Badge>
        <Text size="xs" c="dimmed">{callLabel(bundle.selected)}</Text>
      </Group>
    );
  }

  return (
    <Stack gap={4} mt="xs">
      {bundles.map((bundle) =>
        bundle.selected.length === 1 ? (
          <Box key={bundle.group} pl={32}>{bundleBadge(bundle)}</Box>
        ) : (
          <Accordion key={bundle.group} chevronPosition="left" variant="unstyled">
            <Accordion.Item value={bundle.group}>
              <Accordion.Control py={2}>{bundleBadge(bundle)}</Accordion.Control>
              <Accordion.Panel>
                <Group gap="xs">
                  {bundle.selected.map((modulation) => (
                    <Group key={modulation} gap={5}>
                      <Badge variant="outline" radius="sm">{modulation}</Badge>
                      <Text size="xs" c="dimmed">{callLabel([modulation])}</Text>
                    </Group>
                  ))}
                </Group>
              </Accordion.Panel>
            </Accordion.Item>
          </Accordion>
        )
      )}
    </Stack>
  );
}

function SampleRangeInput({
  sampleStart,
  sampleEnd,
  useLimit,
  onSampleStartChange,
  onSampleEndChange,
}: {
  sampleStart: number;
  sampleEnd: number;
  useLimit: boolean;
  onSampleStartChange: (value: number) => void;
  onSampleEndChange: (value: number) => void;
}) {
  return (
    <Group grow align="flex-start">
        <NumberInput
          label="Start sample"
          min={0}
          value={sampleStart}
          onChange={(value) => onSampleStartChange(typeof value === "number" ? Math.max(0, value) : 0)}
        />
        <NumberInput
          label="End sample"
          min={sampleStart + 1}
          value={sampleEnd}
          disabled={!useLimit}
          onChange={(value) => onSampleEndChange(typeof value === "number" ? Math.max(sampleStart + 1, value) : sampleStart + 1)}
        />
    </Group>
  );
}
