import { Box, Group, Text } from "@mantine/core";
import { Fragment, type ReactNode } from "react";

export interface CompactMetric {
  label: string;
  value: string | number;
  tone?: string;
  hint?: ReactNode;
}

export interface CompactMetricBreakdownItem {
  label: string;
  value: string | number;
  color?: string;
}

export function CompactMetricBreakdown({
  items,
}: {
  items: CompactMetricBreakdownItem[];
}) {
  return (
    <Group gap={5} mt={4} wrap="wrap">
      {items.map((item, index) => (
        <Fragment key={item.label}>
          {index > 0 && (
            <Text span size="xs" c="dimmed" aria-hidden>
              ·
            </Text>
          )}
          <Text span size="xs" c={item.color} style={{ whiteSpace: "nowrap" }}>
            <Text span inherit fw={700}>{item.value}</Text> {item.label}
          </Text>
        </Fragment>
      ))}
    </Group>
  );
}

export function CompactMetrics({
  metrics,
  withBottomBorder = true,
}: {
  metrics: CompactMetric[];
  withBottomBorder?: boolean;
}) {
  return (
    <Box
      style={{
        display: "grid",
        gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))",
        columnGap: "var(--mantine-spacing-lg)",
        alignItems: "start",
        borderBottom: withBottomBorder
          ? "1px solid var(--mantine-color-gray-3)"
          : undefined,
        paddingBottom: "var(--mantine-spacing-md)",
      }}
    >
      {metrics.map((metric, index) => (
        <Box
          key={metric.label}
          pr="md"
          style={{
            minWidth: 0,
            borderRight:
              index === metrics.length - 1
                ? undefined
                : "1px solid var(--mantine-color-gray-3)",
          }}
        >
          <Text size="sm" c="dimmed" fw={600}>
            {metric.label}
          </Text>
          <Text
            fw={700}
            c={metric.tone}
            style={{ fontSize: 24, lineHeight: 1.2 }}
          >
            {metric.value}
          </Text>
          {metric.hint && (
            <Text component="div" size="sm" c="dimmed" mt={2}>
              {metric.hint}
            </Text>
          )}
        </Box>
      ))}
    </Box>
  );
}
