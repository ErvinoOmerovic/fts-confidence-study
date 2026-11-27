import { Group, Stack, Text } from "@mantine/core";
import type { ReactNode } from "react";

/**
 * Dense inline label + value, used in compact summary rows.
 */
export function Metric({ label, value }: { label: string; value: ReactNode }) {
  return (
    <Group gap={4} wrap="nowrap">
      <Text size="xs" c="dimmed">
        {label}
      </Text>
      <Text size="sm" fw={700}>
        {value}
      </Text>
    </Group>
  );
}

/**
 * Stacked label + large value, used in KPI / summary grids.
 */
export function Stat({
  label,
  value,
  tone,
}: {
  label: string;
  value: ReactNode;
  tone?: string;
}) {
  return (
    <Stack gap={0} style={{ minWidth: 0 }}>
      <Text size="xs" c="dimmed" fw={600}>
        {label}
      </Text>
      <Text c={tone} fw={800} style={{ fontSize: 26, lineHeight: 1.15 }}>
        {value}
      </Text>
    </Stack>
  );
}
