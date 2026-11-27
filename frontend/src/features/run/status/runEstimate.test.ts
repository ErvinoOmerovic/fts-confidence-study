import { describe, expect, it } from "vitest";
import type { RequestProgress, RunJob } from "../../../lib/types";
import { estimateRunCompletion, formatEstimatedDuration } from "./runEstimate";

function request(duration: number, state: RequestProgress["state"] = "completed") {
  return {
    sample_index: 0,
    benchmark: "benchmark",
    modulation: "plain",
    model: "model",
    state,
    started_at: "2026-01-01T10:00:00Z",
    duration_seconds: duration,
  };
}

function runningJob(overrides: Partial<RunJob> = {}): RunJob {
  return {
    job_id: "job",
    config: {
      provider: "provider",
      models: ["model"],
      benchmarks: ["benchmark"],
      modulations: ["plain"],
      max_samples: null,
      sample_start: 0,
      sample_end: null,
      track_format_errors: true,
      track_provider_errors: true,
      parallel: false,
      parallel_workers: 4,
    },
    state: "running",
    submitted_at: "2026-01-01T10:00:00Z",
    started_at: "2026-01-01T10:00:00Z",
    last_update: "2026-01-01T10:01:00Z",
    finished_at: null,
    current: null,
    overall: { completed: 2, total: 10 },
    message: "Running evaluation",
    requests: [request(10), request(20)],
    ...overrides,
  };
}

describe("estimateRunCompletion", () => {
  it("estimates remaining sequential work from recent completed requests", () => {
    const now = new Date("2026-01-01T10:02:00Z");
    const estimate = estimateRunCompletion(runningJob(), now);

    expect(estimate?.remainingSeconds).toBe(120);
    expect(estimate?.completionTime.toISOString()).toBe("2026-01-01T10:04:00.000Z");
  });

  it("accounts for configured parallelism", () => {
    const job = runningJob({
      config: { ...runningJob().config, parallel: true, parallel_workers: 4 },
    });

    expect(estimateRunCompletion(job)?.remainingSeconds).toBe(30);
  });

  it("waits for two successful requests and ignores failures", () => {
    expect(
      estimateRunCompletion(
        runningJob({ requests: [request(10), request(100, "error")] })
      )
    ).toBeNull();
  });
});

describe("formatEstimatedDuration", () => {
  it("formats useful human-readable ranges", () => {
    expect(formatEstimatedDuration(40)).toBe("less than a minute");
    expect(formatEstimatedDuration(600)).toBe("about 10 min");
    expect(formatEstimatedDuration(4_500)).toBe("about 1 hr 15 min");
  });
});
