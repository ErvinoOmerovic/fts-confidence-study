import { Box, Text } from "@mantine/core";

interface AccuracyPillProps {
  value: number;
}

export function AccuracyPill({ value }: AccuracyPillProps) {
  const color = value >= 0.8 ? "teal" : value >= 0.5 ? "yellow" : "red";
  const pct = Math.max(0, Math.min(1, value));
  return (
    <Box
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 10,
        minWidth: 130,
      }}
    >
      <Text
        size="sm"
        fw={600}
        style={{
          width: 52,
          textAlign: "right",
          fontFamily: "var(--mantine-font-family-monospace)",
        }}
      >
        {(value * 100).toFixed(1)}%
      </Text>
      <Box
        style={{
          flex: 1,
          height: 6,
          borderRadius: 3,
          background: "var(--mantine-color-default-hover)",
          overflow: "hidden",
        }}
      >
        <Box
          style={{
            width: "100%",
            height: "100%",
            background: `var(--mantine-color-${color}-6)`,
            transform: `scaleX(${pct})`,
            transformOrigin: "left",
            transition: "transform 300ms ease",
          }}
        />
      </Box>
    </Box>
  );
}
