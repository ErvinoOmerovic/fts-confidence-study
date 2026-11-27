import { Text } from "@mantine/core";
import { DEFAULT_SEED, isPlainModulation } from "../lib/seeds";

/** The modulation seed of a variant; plain variants don't depend on a seed and show nothing. */
export function SeedTag({ modulation, seed }: { modulation: string; seed?: number }) {
  if (isPlainModulation(modulation)) return null;
  return (
    <Text span size="sm" c="dimmed" style={{ whiteSpace: "nowrap" }}>
      · seed {seed ?? DEFAULT_SEED}
    </Text>
  );
}
