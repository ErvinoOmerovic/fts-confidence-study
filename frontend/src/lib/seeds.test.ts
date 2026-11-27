import { describe, expect, it } from "vitest";
import {
  formatSeeds,
  isPlainModulation,
  parseSeed,
  parseSeeds,
  runVariants,
  selectionSeeds,
  variantLabel,
  variantSeeds,
} from "./seeds";
import type { SeedsByVariant } from "./types";

const SEEDS: SeedsByVariant = {
  alpha: { plain: [0], custom: [2, 0], other: [1] },
  beta: { plain: [0], custom: [3] },
};

describe("seeds", () => {
  it("recognizes plain and composed modulations", () => {
    expect(isPlainModulation("plain")).toBe(true);
    expect(isPlainModulation("")).toBe(true);
    expect(isPlainModulation("custom_other")).toBe(false);
  });

  it("lists stored seeds per variant; plain variants always use the default seed", () => {
    expect(variantSeeds(SEEDS, "alpha", "custom")).toEqual([0, 2]);
    expect(variantSeeds(SEEDS, "alpha", "plain")).toEqual([0]);
    expect(variantSeeds(SEEDS, "alpha", "missing")).toEqual([]);
    expect(variantSeeds(undefined, "alpha", "custom")).toEqual([]);
  });

  it("collects the seeds of a selection from its modulated variants", () => {
    expect(selectionSeeds(SEEDS, ["alpha", "beta"], ["plain", "custom"])).toEqual([0, 2, 3]);
    expect(selectionSeeds(SEEDS, ["alpha"], ["plain"])).toEqual([0]);
    expect(selectionSeeds(SEEDS, ["alpha"], [])).toEqual([]);
  });

  it("runs plain variants only once", () => {
    expect(runVariants(["alpha"], ["plain", "custom"], [1, 2])).toEqual([
      { benchmark: "alpha", modulation: "plain", seed: 0 },
      { benchmark: "alpha", modulation: "custom", seed: 1 },
      { benchmark: "alpha", modulation: "custom", seed: 2 },
    ]);
  });

  it("parses integer seeds only", () => {
    expect(parseSeed(" 42 ")).toBe(42);
    expect(parseSeed("-3")).toBe(-3);
    expect(parseSeed("1.5")).toBeNull();
    expect(parseSeed("")).toBeNull();
    expect(parseSeed("99999999999999999999")).toBeNull();
  });

  it("parses seed lists separated by commas or whitespace", () => {
    expect(parseSeeds("2, 0 1,,2")).toEqual([0, 1, 2]);
    expect(parseSeeds(" -1 ")).toEqual([-1]);
    expect(parseSeeds("1, x")).toBeNull();
    expect(parseSeeds("1.5")).toBeNull();
    expect(parseSeeds(" , ")).toBeNull();
  });

  it("labels variants and seed lists", () => {
    expect(variantLabel("alpha", "custom", 3)).toBe("alpha/custom · seed 3");
    expect(variantLabel("alpha", "plain", 3)).toBe("alpha/plain");
    expect(formatSeeds([2, 0, 2])).toBe("0, 2");
    expect(formatSeeds(undefined)).toBe("0");
  });
});
