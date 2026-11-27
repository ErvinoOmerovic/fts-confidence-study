import type { RunJob } from "../../../lib/types";

const MIN_COMPLETED_SAMPLES = 2;
const RECENT_SAMPLE_LIMIT = 20;

export interface RunEstimate {
  remainingSeconds: number;
  completionTime: Date;
  samplesUsed: number;
}

export function estimateRunCompletion(job: RunJob, now = new Date()): RunEstimate | null {
  if (job.state !== "running" || !job.overall) return null;

  const remainingSamples = Math.max(job.overall.total - job.overall.completed, 0);
  if (remainingSamples === 0) {
    return { remainingSeconds: 0, completionTime: now, samplesUsed: 0 };
  }

  const durations = (job.requests ?? [])
    .filter(
      (request) =>
        request.state === "completed" &&
        request.duration_seconds !== null &&
        Number.isFinite(request.duration_seconds) &&
        request.duration_seconds > 0
    )
    .slice(-RECENT_SAMPLE_LIMIT)
    .map((request) => request.duration_seconds as number);

  if (durations.length < MIN_COMPLETED_SAMPLES) return null;

  const averageDuration =
    durations.reduce((total, duration) => total + duration, 0) / durations.length;
  const concurrency = job.config.parallel
    ? Math.max(1, Math.min(job.config.parallel_workers, remainingSamples))
    : 1;
  const remainingSeconds = (averageDuration * remainingSamples) / concurrency;

  return {
    remainingSeconds,
    completionTime: new Date(now.getTime() + remainingSeconds * 1_000),
    samplesUsed: durations.length,
  };
}

export function formatEstimatedDuration(seconds: number) {
  if (seconds < 60) return "less than a minute";

  const minutes = Math.max(1, Math.round(seconds / 60));
  if (minutes < 60) return `about ${minutes} min`;

  const hours = Math.floor(minutes / 60);
  const remainingMinutes = minutes % 60;
  return remainingMinutes === 0
    ? `about ${hours} hr`
    : `about ${hours} hr ${remainingMinutes} min`;
}
