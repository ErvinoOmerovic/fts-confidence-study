import { DEFAULT_SEED, variantSeeds } from "../../lib/seeds";
import type { ChatOptions, ChatSample } from "../../lib/types";

export const DEFAULT_SYSTEM_PROMPT = "Answer the user's question.";

export type ChatFormState = {
  selectedSampleIndex: string | null;
  provider: string;
  model: string;
  benchmark: string;
  modulation: string;
  seed: number;
  promptLeft: string;
  promptRight: string;
  referenceAnswer: string;
  systemPromptLeft: string;
  systemPromptRight: string;
  temperature: number | "";
};

export type ChatFormAction =
  | { type: "optionsLoaded"; options: ChatOptions }
  | { type: "providerChanged"; provider: string; model: string }
  | { type: "modelChanged"; model: string }
  | { type: "temperatureChanged"; temperature: number | "" }
  | { type: "benchmarkChanged"; benchmark: string; modulation: string; seed: number }
  | { type: "modulationChanged"; modulation: string; seed: number }
  | { type: "seedChanged"; seed: number }
  | { type: "sampleApplied"; sample: ChatSample | null }
  | { type: "promptLeftChanged"; promptLeft: string }
  | { type: "promptRightChanged"; promptRight: string }
  | { type: "referenceAnswerChanged"; referenceAnswer: string }
  | { type: "systemPromptLeftChanged"; systemPromptLeft: string }
  | { type: "systemPromptRightChanged"; systemPromptRight: string };

export const initialChatFormState: ChatFormState = {
  selectedSampleIndex: null,
  provider: "",
  model: "",
  benchmark: "",
  modulation: "",
  seed: DEFAULT_SEED,
  promptLeft: "",
  promptRight: "",
  referenceAnswer: "",
  systemPromptLeft: DEFAULT_SYSTEM_PROMPT,
  systemPromptRight: DEFAULT_SYSTEM_PROMPT,
  temperature: "",
};

export function chatFormReducer(
  state: ChatFormState,
  action: ChatFormAction
): ChatFormState {
  switch (action.type) {
    case "optionsLoaded": {
      const firstProvider = action.options.providers[0];
      const firstBenchmark = action.options.benchmarks[0] ?? "";
      const firstModulation = firstBenchmark
        ? action.options.modulations_by_benchmark[firstBenchmark]?.[0] ?? ""
        : "";
      return {
        ...state,
        provider: firstProvider?.name ?? "",
        model: firstProvider?.models[0] ?? "",
        benchmark: firstBenchmark,
        modulation: firstModulation,
        seed: firstSeed(action.options, firstBenchmark, firstModulation),
      };
    }
    case "providerChanged":
      return { ...state, provider: action.provider, model: action.model };
    case "modelChanged":
      return { ...state, model: action.model };
    case "temperatureChanged":
      return { ...state, temperature: action.temperature };
    case "benchmarkChanged":
      return {
        ...state,
        benchmark: action.benchmark,
        modulation: action.modulation,
        seed: action.seed,
        selectedSampleIndex: null,
      };
    case "modulationChanged":
      return {
        ...state,
        modulation: action.modulation,
        seed: action.seed,
        selectedSampleIndex: null,
      };
    case "seedChanged":
      return { ...state, seed: action.seed, selectedSampleIndex: null };
    case "sampleApplied":
      if (!action.sample) {
        return { ...state, selectedSampleIndex: null };
      }
      return {
        ...state,
        selectedSampleIndex: String(action.sample.index),
        promptLeft: action.sample.plain_question,
        promptRight: action.sample.modulated_question,
        referenceAnswer: action.sample.modulated_answer || action.sample.plain_answer,
        systemPromptLeft: action.sample.system_prompt_plain || DEFAULT_SYSTEM_PROMPT,
        systemPromptRight: action.sample.system_prompt_modulated || DEFAULT_SYSTEM_PROMPT,
      };
    case "promptLeftChanged":
      return { ...state, promptLeft: action.promptLeft };
    case "promptRightChanged":
      return { ...state, promptRight: action.promptRight };
    case "referenceAnswerChanged":
      return { ...state, referenceAnswer: action.referenceAnswer };
    case "systemPromptLeftChanged":
      return { ...state, systemPromptLeft: action.systemPromptLeft };
    case "systemPromptRightChanged":
      return { ...state, systemPromptRight: action.systemPromptRight };
  }
}

/** The first stored seed of a variant, or the default seed if there is none. */
export function firstSeed(
  options: ChatOptions | null,
  benchmark: string,
  modulation: string
): number {
  return variantSeeds(options?.seeds, benchmark, modulation)[0] ?? DEFAULT_SEED;
}
