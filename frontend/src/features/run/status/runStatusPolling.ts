import type { RunState } from "../../../lib/types";

export const ACTIVE_POLL_INTERVAL_MS = 2_000;
export const IDLE_POLL_INTERVAL_MS = 60_000;

export function runStatusPollDelay(
  state: RunState | undefined,
  visibilityState: DocumentVisibilityState
): number | null {
  if (visibilityState !== "visible") return null;
  return state === "running" || state === "queued"
    ? ACTIVE_POLL_INTERVAL_MS
    : IDLE_POLL_INTERVAL_MS;
}
