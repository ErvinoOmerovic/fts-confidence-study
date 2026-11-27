import { Grid, Stack, Title } from "@mantine/core";
import { IconTarget } from "@tabler/icons-react";
import { EmptyState } from "../../../components/EmptyState";
import { ChartCard } from "../../../components/charts/ChartCard";
import {
  heatmapAccuracyOption,
  heatmapDeltaOption,
} from "../../../components/charts/options";
import { accuracyMatrix, deltaMatrix } from "../../../lib/metrics";
import type { SampleRow } from "../../../lib/types";

export function HeatPanel({
  rows,
  selBenchmarks,
  selModulations,
}: {
  rows: SampleRow[];
  selBenchmarks: string[];
  selModulations: string[];
}) {
  return (
    <Stack gap="lg">
      {selBenchmarks.map((bm) => {
        const pivot = accuracyMatrix(rows, bm);
        const baseline = selModulations.includes("plain")
          ? "plain"
          : selModulations[0];
        const delta = deltaMatrix(pivot, baseline);
        return (
          <Stack gap="sm" key={bm}>
            <Title order={4}>Benchmark: {bm}</Title>
            <Grid gutter="md">
              <Grid.Col span={{ base: 12, md: 6 }}>
                <ChartCard
                  title={`Accuracy · ${bm}`}
                  option={heatmapAccuracyOption(pivot)}
                />
              </Grid.Col>
              <Grid.Col span={{ base: 12, md: 6 }}>
                {delta ? (
                  <ChartCard
                    title={`Δ vs. '${baseline}' · ${bm}`}
                    option={heatmapDeltaOption(delta, baseline)}
                  />
                ) : (
                  <EmptyState icon={IconTarget} title="No baseline" />
                )}
              </Grid.Col>
            </Grid>
          </Stack>
        );
      })}
    </Stack>
  );
}
