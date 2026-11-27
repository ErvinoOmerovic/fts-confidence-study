import { Box, Card, Group, SimpleGrid, Stack, Text, Title } from "@mantine/core";
import { useMemo } from "react";
import type { SampleRow } from "../../../lib/types";
import { seedAveragedAccuracy } from "../../../lib/metrics";

type SpectrumDatum = {
  modulation: string;
  accuracy: number;
  delta: number;
};

export function RobustnessSpectrum({ rows }: { rows: SampleRow[] }) {
  const spectrum = useMemo(() => buildSpectrum(rows), [rows]);
  if (!spectrum) return null;

  return (
    <Card className="prism-spectrum" padding="lg" shadow="none">
      <Stack gap="md" style={{ position: "relative", zIndex: 1 }}>
        <Group justify="space-between" align="center" wrap="nowrap">
          <Box>
            <Text size="10px" c="dimmed" fw={700} tt="uppercase" style={{ letterSpacing: "0.12em" }}>
              Current selection
            </Text>
            <Title order={4} mt={2}>Robustness spectrum</Title>
            <Text size="xs" c="dimmed" mt={2}>
              How accuracy moves away from the {spectrum.baselineName} baseline.
            </Text>
          </Box>
          <Box className="prism-spectrum-baseline">
            <Text size="10px" c="dimmed" fw={700} tt="uppercase">{spectrum.baselineName} baseline</Text>
            <Text fz={27} fw={700} ff="var(--mantine-font-family-monospace)" lh={1.1}>
              {(spectrum.baselineAccuracy * 100).toFixed(1)}%
            </Text>
          </Box>
        </Group>

        {spectrum.deltas.length === 0 ? (
          <Text size="sm" c="dimmed">Select another modulation to reveal robustness change.</Text>
        ) : (
          <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }} spacing="sm">
            {spectrum.deltas.map((datum) => (
              <SpectrumRow key={datum.modulation} datum={datum} />
            ))}
          </SimpleGrid>
        )}
      </Stack>
    </Card>
  );
}

function SpectrumRow({ datum }: { datum: SpectrumDatum }) {
  const width = Math.min(48, Math.max(1.5, Math.abs(datum.delta) * 100));
  const isDrop = datum.delta < 0;

  return (
    <Box className="prism-spectrum-item">
      <Group justify="space-between" mb={7} gap="xs" wrap="nowrap">
        <Text size="sm" fw={600}>{datum.modulation}</Text>
        <Text
          size="xs"
          fw={700}
          className={isDrop ? "prism-spectrum-value-drop" : "prism-spectrum-value-gain"}
          ff="var(--mantine-font-family-monospace)"
        >
          {datum.delta > 0 ? "+" : ""}{(datum.delta * 100).toFixed(1)} pp
        </Text>
      </Group>
      <Box className="prism-spectrum-track" aria-hidden="true">
        <Box className="prism-spectrum-origin" />
        <Box
          className={`prism-spectrum-delta ${isDrop ? "prism-spectrum-delta-drop" : "prism-spectrum-delta-gain"}`}
          style={{
            left: isDrop ? `${50 - width}%` : "50%",
            width: `${width}%`,
          }}
        />
      </Box>
      <Text size="10px" c="dimmed" mt={5}>{(datum.accuracy * 100).toFixed(1)}% accuracy</Text>
    </Box>
  );
}

function buildSpectrum(rows: SampleRow[]) {
  if (rows.length === 0) return null;
  const modulationNames = [...new Set(rows.map((row) => row.modulation))];
  const baselineName = modulationNames.includes("plain") ? "plain" : modulationNames[0];
  const baselineRows = rows.filter((row) => row.modulation === baselineName);
  if (baselineRows.length === 0) return null;
  const baselineAccuracy = seedAveragedAccuracy(baselineRows);
  const deltas = modulationNames
    .filter((name) => name !== baselineName)
    .map((modulation) => {
      const subset = rows.filter((row) => row.modulation === modulation);
      const accuracy = seedAveragedAccuracy(subset);
      return { modulation, accuracy, delta: accuracy - baselineAccuracy };
    })
    .sort((a, b) => a.delta - b.delta)
    .slice(0, 6);

  return { baselineName, baselineAccuracy, deltas };
}
