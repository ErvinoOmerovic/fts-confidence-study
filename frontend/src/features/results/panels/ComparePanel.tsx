import { Stack } from "@mantine/core";
import { ChartCard } from "../../../components/charts/ChartCard";
import { barAccuracyOption } from "../../../components/charts/options";
import { perComboSummary } from "../../../lib/metrics";
import type { SampleRow } from "../../../lib/types";

export function ComparePanel({
  rows,
  selBenchmarks,
}: {
  rows: SampleRow[];
  selBenchmarks: string[];
}) {
  const summary = perComboSummary(rows);
  return (
    <Stack gap="lg">
      {selBenchmarks.map((bm) => (
        <ChartCard
          key={bm}
          title={`Accuracy per Model × Modulation · ${bm}`}
          option={barAccuracyOption(summary, bm)}
        />
      ))}
    </Stack>
  );
}
