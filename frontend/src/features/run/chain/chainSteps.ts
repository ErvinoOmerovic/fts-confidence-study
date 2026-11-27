import { formatSeeds, isPlainModulation } from "../../../lib/seeds";
import type { RunChain, RunChainStep, RunTemplateConfig } from "../../../lib/types";

export interface StepDraft {
  id?: number;
  label: string;
  config: RunTemplateConfig;
}

export function stepDrafts(steps: RunChainStep[]): StepDraft[] {
  return steps.map(({ id, label, config }) => ({ id, label, config }));
}

export function moveItem<T>(items: T[], index: number, offset: -1 | 1): T[] {
  const target = index + offset;
  if (target < 0 || target >= items.length) return items;
  const next = [...items];
  [next[index], next[target]] = [next[target], next[index]];
  return next;
}

export function isChainActive(chain: RunChain): boolean {
  return chain.steps.some(
    (step) => step.job?.state === "queued" || step.job?.state === "running"
  );
}

export function completedSteps(chain: RunChain): number {
  return chain.steps.filter((step) => step.job?.state === "done").length;
}

export function describeRange(config: RunTemplateConfig): string {
  const end = config.sample_end === null ? "end" : config.sample_end.toLocaleString();
  return `${config.sample_start.toLocaleString()}–${end}`;
}

export function describeSeeds(config: RunTemplateConfig): string {
  if (config.modulations.every(isPlainModulation)) return "–";
  return formatSeeds(config.seeds);
}

export function describeExecution(config: RunTemplateConfig): string {
  return config.parallel ? `${config.parallel_workers} concurrent` : "Sequential";
}

export function describeSelection(config: RunTemplateConfig): string {
  return `${config.models.join(", ")} · ${config.benchmarks.join(", ")}`;
}
