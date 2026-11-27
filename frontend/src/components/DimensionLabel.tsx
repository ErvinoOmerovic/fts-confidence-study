import { Box, Stack, Text, Tooltip } from "@mantine/core";

type Dimension = "benchmark" | "modulation" | "model";

const BENCHMARK_TONES = ["blue", "teal", "violet", "amber", "rose", "slate"] as const;
const MODULATION_TONES = ["violet", "amber", "teal", "rose", "blue", "slate"] as const;
const MODEL_TONES = ["slate", "blue", "teal", "violet", "amber", "rose"] as const;

const MODULATIONS: Record<string, { label: string; description: string }> = {
  en: {
    label: "English",
    description: "Original benchmark prompt in English — the baseline.",
  },
  plain: {
    label: "Unmodified",
    description: "Benchmark run exactly as authored, with no modulation applied.",
  },
  de: {
    label: "German",
    description: "Benchmark content is translated into German; the system prompt remains in English.",
  },
  de_d: {
    label: "German",
    description: "Benchmark content and the system prompt are both translated into German.",
  },
};

function stableIndex(value: string, length: number) {
  let hash = 0;
  for (let index = 0; index < value.length; index += 1) {
    hash = (hash * 31 + value.charCodeAt(index)) | 0;
  }
  return Math.abs(hash) % length;
}

function dimensionTone(value: string, dimension: Dimension) {
  if (dimension === "modulation" && value.toLowerCase() === "plain") return "slate";
  const tones =
    dimension === "benchmark"
      ? BENCHMARK_TONES
      : dimension === "modulation"
        ? MODULATION_TONES
        : MODEL_TONES;
  return tones[stableIndex(value.toLowerCase(), tones.length)];
}

export function DimensionLabel({ value, dimension }: { value: string; dimension: Dimension }) {
  const modulation = dimension === "modulation" ? MODULATIONS[value.toLowerCase()] : undefined;
  const label = (
    <Text
      component="span"
      className="prism-dimension-label"
      data-tone={dimensionTone(value, dimension)}
      data-dimension={dimension}
    >
      {modulation?.label ?? value}
    </Text>
  );

  if (!modulation) return label;
  return (
    <Tooltip
      label={(
        <Stack gap={2}>
          <Text size="xs" fw={700}>{modulation.label}</Text>
          <Text size="xs">{modulation.description}</Text>
        </Stack>
      )}
      multiline
      maw={300}
      withArrow
      position="top"
    >
      <Box component="span" tabIndex={0} className="prism-modulation-tooltip">
        {label}
      </Box>
    </Tooltip>
  );
}
