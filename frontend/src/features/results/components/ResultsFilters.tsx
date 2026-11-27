import { Button, Card, Grid, Group, MultiSelect, Text } from "@mantine/core";
import { ModulationGroupSelect } from "../../../components/ModulationGroupSelect";
import { useModulationGroups } from "../../../lib/modulationDefinitions";
import type { Dimensions } from "../../../lib/types";

export function ResultsFilters({
  dims,
  selectedBenchmarks,
  selectedModulations,
  selectedModels,
  onBenchmarksChange,
  onModulationsChange,
  onModelsChange,
  onShowAll,
  onClear,
}: {
  dims: Dimensions;
  selectedBenchmarks: string[];
  selectedModulations: string[];
  selectedModels: string[];
  onBenchmarksChange: (value: string[]) => void;
  onModulationsChange: (value: string[]) => void;
  onModelsChange: (value: string[]) => void;
  onShowAll: () => void;
  onClear: () => void;
}) {
  const modulationGroups = useModulationGroups(dims.modulations);

  return (
    <Card padding="md" shadow="none">
      <Group justify="space-between" mb="xs">
        <Text size="sm" c="dimmed" fw={600}>Filters</Text>
        <Group gap={6}>
          <Button variant="subtle" color="gray" size="compact-xs" onClick={onClear}>Clear</Button>
          <Button variant="subtle" size="compact-xs" onClick={onShowAll}>Show all</Button>
        </Group>
      </Group>
      <Grid gutter="sm" style={{ flex: 1 }}>
        <Grid.Col span={{ base: 12, md: 4 }}>
          <MultiSelect
            label="Benchmark"
            data={dims.benchmarks}
            value={selectedBenchmarks}
            onChange={onBenchmarksChange}
            searchable
          />
        </Grid.Col>
        <Grid.Col span={{ base: 12, md: 4 }}>
          <ModulationGroupSelect
            mode="bundles"
            label="Modulation"
            groups={modulationGroups}
            value={selectedModulations}
            onChange={onModulationsChange}
          />
        </Grid.Col>
        <Grid.Col span={{ base: 12, md: 4 }}>
          <MultiSelect
            label="Model"
            data={dims.models}
            value={selectedModels}
            onChange={onModelsChange}
            searchable
          />
        </Grid.Col>
      </Grid>
    </Card>
  );
}
