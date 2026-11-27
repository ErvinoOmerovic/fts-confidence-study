import type { SeedsByVariant } from "./types";

/** Seed of plain benchmarks and the default seed for modulated benchmarks. */
export const DEFAULT_SEED = 0;

/** Whether a (possibly composed) modulation name leaves the benchmark unmodulated. */
export function isPlainModulation(modulation: string): boolean {
  return modulation.split("_").every((part) => part === "" || part === "plain");
}

/** The seed that identifies a stored variant; plain variants always use the default seed. */
export function variantSeed(modulation: string, seed: number): number {
  return isPlainModulation(modulation) ? DEFAULT_SEED : seed;
}

/** Stored seeds of one benchmark variant in ascending order. */
export function variantSeeds(
  seeds: SeedsByVariant | undefined,
  benchmark: string,
  modulation: string
): number[] {
  if (isPlainModulation(modulation)) return [DEFAULT_SEED];
  return sortSeeds(seeds?.[benchmark]?.[modulation] ?? []);
}

/** Seeds stored for any modulated variant of the selection; plain variants don't add any. */
export function selectionSeeds(
  seeds: SeedsByVariant | undefined,
  benchmarks: string[],
  modulations: string[]
): number[] {
  const modulated = modulations.filter((modulation) => !isPlainModulation(modulation));
  if (!modulated.length) return modulations.length ? [DEFAULT_SEED] : [];
  return sortSeeds(
    benchmarks.flatMap((benchmark) =>
      modulated.flatMap((modulation) => variantSeeds(seeds, benchmark, modulation))
    )
  );
}

export interface RunVariant {
  benchmark: string;
  modulation: string;
  seed: number;
}

/** Distinct benchmark/modulation/seed variants of a run; plain variants are run once. */
export function runVariants(
  benchmarks: string[],
  modulations: string[],
  seeds: number[]
): RunVariant[] {
  const variants = new Map<string, RunVariant>();
  for (const benchmark of benchmarks) {
    for (const modulation of modulations) {
      for (const seed of seeds) {
        const variant = { benchmark, modulation, seed: variantSeed(modulation, seed) };
        variants.set(JSON.stringify(variant), variant);
      }
    }
  }
  return Array.from(variants.values());
}

/** Label of a benchmark variant; the seed is only shown for modulated variants. */
export function variantLabel(benchmark: string, modulation: string, seed?: number): string {
  const name = `${benchmark}/${modulation}`;
  return isPlainModulation(modulation) ? name : `${name} · seed ${seed ?? DEFAULT_SEED}`;
}

/** Distinct seeds in ascending order. */
export function sortSeeds(seeds: Iterable<number>): number[] {
  return Array.from(new Set(seeds)).sort((a, b) => a - b);
}

/** Parse a seed typed by the user; integers only. */
export function parseSeed(value: string): number | null {
  const trimmed = value.trim();
  if (!/^-?\d+$/.test(trimmed)) return null;
  const seed = Number(trimmed);
  return Number.isSafeInteger(seed) ? seed : null;
}

/** Parse a list of seeds separated by commas or whitespace; null unless it holds only integers. */
export function parseSeeds(value: string): number[] | null {
  const parts = value.split(/[\s,]+/).filter(Boolean);
  if (!parts.length) return null;
  const seeds = parts.map(parseSeed);
  return seeds.every((seed): seed is number => seed !== null) ? sortSeeds(seeds) : null;
}

/** Compact label of a seed list, e.g. "0, 1, 2". */
export function formatSeeds(seeds: number[] | undefined): string {
  return sortSeeds(seeds?.length ? seeds : [DEFAULT_SEED]).join(", ");
}
