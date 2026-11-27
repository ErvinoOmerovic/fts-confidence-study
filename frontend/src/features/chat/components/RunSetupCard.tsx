import { Button, Card, Grid, Group, Kbd, NumberInput, Select, Stack, Text, Title } from "@mantine/core";
import { IconPlayerPlay, IconPlayerStop } from "@tabler/icons-react";
import { ModulationGroupSelect } from "../../../components/ModulationGroupSelect";
import { useModulationGroups } from "../../../lib/modulationDefinitions";
import type { ChatOptions, ChatSample } from "../../../lib/types";

export function RunSetupCard({
  options,
  provider,
  providerModels,
  model,
  temperature,
  benchmark,
  compatibleModulations,
  modulation,
  seeds,
  seed,
  samples,
  selectedSampleIndex,
  canRun,
  running,
  runHelp,
  onProviderChange,
  onModelChange,
  onTemperatureChange,
  onBenchmarkChange,
  onModulationChange,
  onSeedChange,
  onSampleChange,
  onRun,
  onStop,
}: {
  options: ChatOptions | null;
  provider: string;
  providerModels: string[];
  model: string;
  temperature: number | "";
  benchmark: string;
  compatibleModulations: string[];
  modulation: string;
  seeds: number[];
  seed: number;
  samples: ChatSample[];
  selectedSampleIndex: string | null;
  canRun: boolean;
  running: boolean;
  runHelp: string | null;
  onProviderChange: (value: string | null) => void;
  onModelChange: (value: string | null) => void;
  onTemperatureChange: (value: number | "") => void;
  onBenchmarkChange: (value: string | null) => void;
  onModulationChange: (value: string | null) => void;
  onSeedChange: (seed: number) => void;
  onSampleChange: (value: string | null) => void;
  onRun: () => void;
  onStop: () => void;
}) {
  const modulationGroups = useModulationGroups(compatibleModulations);

  return (
    <Card p="md">
      <Stack gap="sm">
        <Title order={4}>Comparison setup</Title>
        <Grid gutter="sm">
          <Grid.Col span={{ base: 12, md: 3 }}>
            <Select
              size="sm"
              label="Provider"
              data={options?.providers.map((item) => item.name) ?? []}
              value={provider}
              onChange={onProviderChange}
            />
          </Grid.Col>
          <Grid.Col span={{ base: 12, md: 3 }}>
            <Select
              size="sm"
              label="Model"
              data={providerModels}
              value={model}
              onChange={onModelChange}
              searchable
            />
          </Grid.Col>
          <Grid.Col span={{ base: 12, md: 3 }}>
            <NumberInput
              size="sm"
              label="Temperature"
              placeholder="Provider default"
              min={0}
              max={2}
              step={0.1}
              value={temperature}
              onChange={(value) => onTemperatureChange(typeof value === "number" ? value : "")}
            />
          </Grid.Col>
          <Grid.Col span={{ base: 12, md: 3 }}>
            <Select
              size="sm"
              label="Benchmark"
              data={options?.benchmarks ?? []}
              value={benchmark}
              onChange={onBenchmarkChange}
              searchable
            />
          </Grid.Col>
          <Grid.Col span={{ base: 12, md: 3 }}>
            <ModulationGroupSelect
              mode="single"
              size="sm"
              label="Modulation"
              groups={modulationGroups}
              value={modulation || null}
              onChange={onModulationChange}
            />
          </Grid.Col>
          <Grid.Col span={{ base: 12, md: 2 }}>
            <Select
              size="sm"
              label="Seed"
              data={seeds.map(String)}
              value={String(seed)}
              onChange={(value) => {
                if (value !== null) onSeedChange(Number(value));
              }}
              allowDeselect={false}
              disabled={seeds.length <= 1}
            />
          </Grid.Col>
          <Grid.Col span={{ base: 12, md: 7 }}>
            <Select
              size="sm"
              label="Sample"
              data={samples.map((sample) => ({
                value: String(sample.index),
                label: `#${sample.index} · ${sample.plain_question.slice(0, 90)}`,
              }))}
              value={selectedSampleIndex}
              onChange={onSampleChange}
              searchable
              clearable
            />
          </Grid.Col>
        </Grid>
        <Group gap="sm">
          {running ? (
            <Button
              size="sm"
              leftSection={<IconPlayerStop size={16} />}
              color="red"
              variant="subtle"
              onClick={onStop}
            >
              Stop comparison
            </Button>
          ) : (
            <Button
              size="sm"
              leftSection={<IconPlayerPlay size={16} />}
              onClick={onRun}
              disabled={!canRun}
            >
              Compare responses
            </Button>
          )}
          {runHelp && !running && <Text size="xs" c="dimmed">{runHelp}</Text>}
          {!runHelp && !running && (
            <Text size="xs" c="dimmed">
              Tip: press <Kbd size="xs">Ctrl/⌘</Kbd> + <Kbd size="xs">Enter</Kbd> in a prompt to compare.
            </Text>
          )}
        </Group>
      </Stack>
    </Card>
  );
}
