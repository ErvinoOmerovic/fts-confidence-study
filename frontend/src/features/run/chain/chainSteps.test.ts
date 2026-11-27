import { describe, expect, it } from "vitest";
import type { RunChain, RunChainStep, RunJobState, RunTemplateConfig } from "../../../lib/types";
import {
  completedSteps,
  describeExecution,
  describeRange,
  describeSelection,
  isChainActive,
  moveItem,
  stepDrafts,
} from "./chainSteps";

const config: RunTemplateConfig = {
  provider: "openrouter",
  models: ["gemma"],
  benchmarks: ["gsm8k"],
  modulations: ["plain"],
  max_samples: null,
  sample_start: 0,
  sample_end: 100,
  track_format_errors: true,
  track_provider_errors: true,
  parallel: false,
  parallel_workers: 5,
};

function step(id: number, state: RunJobState | null): RunChainStep {
  return {
    id,
    position: id,
    label: `step ${id}`,
    config,
    job:
      state === null
        ? null
        : {
            job_id: `job-${id}`,
            state,
            submitted_at: "2026-11-11T10:00:00+01:00",
            started_at: null,
            finished_at: null,
            message: null,
            run_ids: [],
          },
  };
}

function chain(...steps: RunChainStep[]): RunChain {
  return { id: 1, name: "study", created_at: "2026-11-11T10:00:00+01:00", steps };
}

describe("moveItem", () => {
  it("swaps an item with its neighbour", () => {
    expect(moveItem(["a", "b", "c"], 1, -1)).toEqual(["b", "a", "c"]);
    expect(moveItem(["a", "b", "c"], 1, 1)).toEqual(["a", "c", "b"]);
  });

  it("keeps items at the edges in place", () => {
    const items = ["a", "b"];
    expect(moveItem(items, 0, -1)).toBe(items);
    expect(moveItem(items, 1, 1)).toBe(items);
  });
});

describe("chain progress", () => {
  it("is active while any step waits or runs", () => {
    expect(isChainActive(chain(step(1, "done"), step(2, "queued")))).toBe(true);
    expect(isChainActive(chain(step(1, "running")))).toBe(true);
    expect(isChainActive(chain(step(1, "done"), step(2, "error"), step(3, null)))).toBe(false);
  });

  it("counts finished steps", () => {
    expect(completedSteps(chain(step(1, "done"), step(2, "cancelled"), step(3, "done")))).toBe(2);
  });
});

describe("step descriptions", () => {
  it("drops the job when steps are sent back for editing", () => {
    expect(stepDrafts([step(4, "done")])).toEqual([{ id: 4, label: "step 4", config }]);
  });

  it("formats range and execution", () => {
    expect(describeRange(config)).toBe("0–100");
    expect(describeRange({ ...config, sample_end: null })).toBe("0–end");
    expect(describeExecution(config)).toBe("Sequential");
    expect(describeExecution({ ...config, parallel: true, parallel_workers: 8 })).toBe(
      "8 concurrent"
    );
    expect(describeSelection({ ...config, benchmarks: ["gsm8k", "mmlu"] })).toBe(
      "gemma · gsm8k, mmlu"
    );
  });
});
