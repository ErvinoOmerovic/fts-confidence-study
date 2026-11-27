import { Stack } from "@mantine/core";
import { ChartCard } from "../../../components/charts/ChartCard";
import { scatterParetoOption } from "../../../components/charts/options";
import { perComboSummary } from "../../../lib/metrics";
import type { SampleRow } from "../../../lib/types";

export function PerfPanel({ rows }: { rows: SampleRow[] }) {
  const summary = perComboSummary(rows);
  return (
    <Stack gap="lg">
      <ChartCard
        title="Accuracy vs. Total Tokens"
        option={scatterParetoOption(summary)}
      />
    </Stack>
  );
}
