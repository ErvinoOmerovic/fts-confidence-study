import { describe, expect, it } from "vitest";
import { sameRunConfig } from "./runTemplates";
import type { RunTemplateConfig } from "./types";

const config: RunTemplateConfig = {
  provider: "openrouter",
  models: ["gemma"],
  benchmarks: ["gsm8k"],
  modulations: ["plain", "rude"],
  max_samples: null,
  sample_start: 0,
  sample_end: 50,
  track_format_errors: true,
  track_provider_errors: true,
  parallel: false,
  parallel_workers: 5,
  diagnostic_capture: false,
};

describe("sameRunConfig", () => {
  it("ignores key order", () => {
    const reordered = Object.fromEntries(Object.entries(config).reverse()) as RunTemplateConfig;
    expect(sameRunConfig(config, reordered)).toBe(true);
  });

  it("detects changed settings", () => {
    expect(sameRunConfig(config, { ...config, sample_end: 100 })).toBe(false);
    expect(sameRunConfig(config, { ...config, modulations: ["plain"] })).toBe(false);
  });
});
