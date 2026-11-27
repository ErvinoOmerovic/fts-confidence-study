import type { RunOptions } from "../../lib/types";

export function compatibleForBenchmarks(
  selectedBenchmarks: string[],
  sourceOptions: RunOptions | null
) {
  if (!sourceOptions || selectedBenchmarks.length === 0) return [];
  const [first, ...rest] = selectedBenchmarks;
  return (sourceOptions.benchmarks[first] ?? []).filter((modulation) =>
    rest.every((benchmark) => sourceOptions.benchmarks[benchmark]?.includes(modulation))
  );
}
