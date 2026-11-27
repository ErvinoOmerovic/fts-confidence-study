import { describe, expect, it } from "vitest";
import {
  ACTIVE_POLL_INTERVAL_MS,
  IDLE_POLL_INTERVAL_MS,
  runStatusPollDelay,
} from "./runStatusPolling";

describe("runStatusPollDelay", () => {
  it("polls active and queued evaluations frequently", () => {
    expect(runStatusPollDelay("running", "visible")).toBe(ACTIVE_POLL_INTERVAL_MS);
    expect(runStatusPollDelay("queued", "visible")).toBe(ACTIVE_POLL_INTERVAL_MS);
  });

  it("backs off when no evaluation is active", () => {
    expect(runStatusPollDelay("done", "visible")).toBe(IDLE_POLL_INTERVAL_MS);
    expect(runStatusPollDelay("idle", "visible")).toBe(IDLE_POLL_INTERVAL_MS);
  });

  it("does not poll while the document is hidden", () => {
    expect(runStatusPollDelay("running", "hidden")).toBeNull();
  });
});
