export type RunState = "idle" | "queued" | "running" | "done" | "error";
export type RunJobState = "queued" | "running" | "done" | "error" | "cancelled";

export interface Available {
  models: string[];
  benchmarks: string[];
  modulations: string[];
  seeds?: number[];
}

/** Stored modulation seeds per benchmark and modulation. */
export type SeedsByVariant = Record<string, Record<string, number[]>>;

export interface CurrentItem {
  key?: string | null;
  benchmark: string;
  modulation: string;
  seed?: number;
  model: string;
  item: number;
  total: number;
  sample_start: number;
  sample_end: number | null;
  benchmark_total: number | null;
}

export interface Overall {
  completed: number;
  total: number;
}

export interface RequestProgress {
  key?: string | null;
  sample_index: number;
  benchmark: string;
  modulation: string;
  seed?: number;
  model: string;
  state: "running" | "completed" | "error";
  started_at: string;
  duration_seconds: number | null;
  error_message?: string | null;
}

export interface RunStatusData {
  state: RunState;
  active: RunJob | null;
  queued: QueuedRunJob[];
  last_finished: RunJob | null;
}

export interface RunRequest {
  provider: string;
  models: string[];
  benchmarks: string[];
  modulations: string[];
  /** Modulation seeds to evaluate; plain variants are evaluated once regardless. */
  seeds?: number[];
  max_samples: number | null;
  sample_start: number;
  sample_end: number | null;
  track_format_errors: boolean;
  track_provider_errors: boolean;
  retry_result_ids?: number[] | null;
  resume_run_id?: number | null;
  parallel: boolean;
  parallel_workers: number;
  diagnostic_capture?: boolean;
}

/** A reusable run configuration; it never continues a specific earlier run. */
export type RunTemplateConfig = Omit<RunRequest, "resume_run_id" | "retry_result_ids">;

export interface RunTemplate {
  id: number;
  name: string;
  config: RunTemplateConfig;
  created_at: string;
}

export interface RunChainStepJob {
  job_id: string;
  state: RunJobState;
  submitted_at: string;
  started_at: string | null;
  finished_at: string | null;
  message: string | null;
  run_ids: number[];
}

export interface RunChainStep {
  id: number;
  position: number;
  label: string;
  config: RunTemplateConfig;
  job: RunChainStepJob | null;
}

export interface RunChain {
  id: number;
  name: string;
  created_at: string;
  steps: RunChainStep[];
}

export interface ProviderOption {
  name: string;
  models: string[];
}

export interface LLMJudgeOption {
  enabled: boolean;
  judge?: string | null;
  provider: string | null;
  model: string | null;
  save_output: boolean;
}

export interface PosthocJudgeDefinition {
  name: string;
  provider: string;
  model: string;
  resolved_model: string;
}

export interface PosthocJudgeJob {
  job_id: string;
  run_id: number;
  judge: string;
  state: "queued" | "running" | "done" | "error" | "stopped";
  submitted_at: string;
  started_at: string | null;
  finished_at: string | null;
  total: number;
  completed: number;
  accepted: number;
  rejected: number;
  errors: number;
  message: string;
  parallel: boolean;
  parallel_workers: number;
}

export interface RunOptions {
  providers: ProviderOption[];
  benchmarks: Record<string, string[]>;
  seeds?: SeedsByVariant;
  modulation_definitions?: string[];
  modulation_definition_details?: ModulationDefinitionOption[];
  judges?: Record<string, Record<string, LLMJudgeOption | null>>;
  recent_runs?: RecentRunOption[];
  diagnostics_logging_enabled?: boolean;
}

export interface ModulationDefinitionOption {
  name: string;
  type: string;
  system_text: string | null;
  custom: boolean;
  category: string;
}

export interface CreateModulationDefinitionRequest {
  name: string;
  system_text: string;
  overwrite: boolean;
}

export interface CreateModulationDefinitionResponse {
  definition: ModulationDefinitionOption;
  modulation_definitions: string[];
  modulation_definition_details: ModulationDefinitionOption[];
}

export interface CreateModulationsRequest {
  benchmarks: string[];
  steps: string[];
  overwrite: boolean;
  seeds: number[];
}

export interface CreateModulationsResponse {
  name: string;
  created: string[];
  skipped: string[];
  benchmarks: Record<string, string[]>;
  seeds?: SeedsByVariant;
}

export interface RecentRunOption {
  run_id: number;
  model: string;
  benchmark: string;
  modulation: string;
  seed?: number;
  time_start: string | null;
  sample_start: number;
  sample_end: number | null;
  benchmark_total: number | null;
  completed: number;
  next_start: number;
}

export interface AnalysisRunSummary {
  run_id: number;
  model: string;
  benchmark: string;
  modulation: string;
  seed?: number;
  system_prompt: string;
  time_start: string | null;
  sample_start: number;
  sample_end: number | null;
  benchmark_size: number | null;
  completed: number;
  correct_count: number;
  incorrect_count: number;
  accuracy: number | null;
  error_count: number;
  judge_count: number;
  thinking_count: number;
  avg_reasoning_tokens: number | null;
  max_reasoning_tokens: number | null;
  avg_judge_reasoning_tokens: number | null;
  max_judge_reasoning_tokens: number | null;
}

export interface RunSubmissionResponse {
  job_id: string;
  state: "queued";
  queue_position: number;
}

export interface RunJob {
  job_id: string;
  config: RunRequest;
  state: Exclude<RunJobState, "queued">;
  submitted_at: string;
  started_at: string | null;
  last_update: string | null;
  finished_at: string | null;
  current: CurrentItem | null;
  combinations?: Record<string, CurrentItem>;
  overall: Overall | null;
  message: string | null;
  requests: RequestProgress[];
  diagnostic_events?: DiagnosticEvent[];
}

export interface DiagnosticEvent {
  job_id: string;
  sequence: number;
  run_id: number | null;
  sample_index: number | null;
  timestamp: string;
  stage: string;
  level: "info" | "warning" | "error";
  duration_seconds: number | null;
  payload: Record<string, unknown>;
}

export interface DiagnosticPreview {
  provider: string;
  provider_type: string;
  provider_base_url: string | null;
  model: string;
  resolved_model: string;
  benchmark: string;
  modulation: string;
  seed?: number;
  sample_index: number;
  benchmark_size: number;
  messages: { role: "system" | "user"; content: string }[];
  reference_answer: string;
  comparison_type: "equals" | "contains";
  answer_extraction: "none" | "last_line";
  request_options: Record<string, unknown>;
  judge: Record<string, unknown>;
}

export interface QueuedRunJob {
  job_id: string;
  position: number;
  config: RunRequest;
  submitted_at: string;
}

export interface SampleRow {
  result_id: number;
  index: number;
  sample_index?: number | null;
  question: string;
  truth: string;
  prediction: string;
  correct: boolean;
  deterministic_correct?: boolean | null;
  judge_correct?: boolean | null;
  human_correct?: boolean | null;
  human_reviewed_at?: string | null;
  time: number | null;
  prompt_tokens: number | null;
  completion_tokens: number | null;
  total_tokens: number | null;
  reasoning_tokens: number | null;
  judge_evaluation: string | null;
  judge_reasoning_tokens: number | null;
  judge_used: boolean;
  judge_error: string | null;
  error_type: string | null;
  error_message: string | null;
  error_details: string | null;
  benchmark: string;
  modulation: string;
  seed?: number;
  model: string;
  run_id: number;
}

export interface ResultDetail {
  result_id: number;
  sample_index: number | null;
  question: string;
  truth: string;
  prediction: string;
  thinking: string;
  correct: boolean;
  deterministic_correct?: boolean | null;
  judge_correct?: boolean | null;
  human_correct?: boolean | null;
  human_reviewed_at?: string | null;
  time: number | null;
  prompt_tokens: number | null;
  completion_tokens: number | null;
  total_tokens: number | null;
  reasoning_tokens: number | null;
  judge_evaluation: string | null;
  judge_reasoning_tokens: number | null;
  judge_used: boolean;
  judge_error: string | null;
  error_type: string | null;
  error_message: string | null;
  error_details: string | null;
  benchmark: string;
  modulation: string;
  seed?: number;
  model: string;
  run_id: number;
  system_prompt: string;
  time_start: string | null;
  sample_start: number;
  sample_end: number | null;
  benchmark_size: number | null;
}

export interface ManifestEntry {
  benchmark: string;
  modulation: string;
  model: string;
  path: string;
}

export interface Dimensions {
  benchmarks: string[];
  modulations: string[];
  models: string[];
}

export interface ChatOptions {
  providers: ProviderOption[];
  benchmarks: string[];
  modulations_by_benchmark: Record<string, string[]>;
  seeds?: SeedsByVariant;
  sample_preview_limit: number;
}

export interface ChatSample {
  benchmark: string;
  index: number;
  plain_question: string;
  modulated_question: string;
  plain_answer: string;
  modulated_answer: string;
  comparison_type: "equals" | "contains";
  system_prompt_plain: string;
  system_prompt_modulated: string;
}

export interface ChatRunRequest {
  provider: string;
  model: string;
  benchmark: string | null;
  sample_index: number | null;
  comparison_modulation: string;
  seed: number;
  question: string | null;
  modulated_question: string | null;
  reference_answer: string | null;
  system_prompt: string | null;
  system_prompt_left: string | null;
  system_prompt_right: string | null;
  temperature: number | null;
  max_tokens: number | null;
}

export interface ChatSideOutput {
  text: string;
  thinking: string;
  time: number;
  prompt_tokens: number | null;
  completion_tokens: number | null;
  total_tokens: number | null;
  reasoning_tokens: number | null;
  error_type: string | null;
  error_message: string | null;
  error_details: string | null;
}

export interface ChatEvaluation {
  event?: "evaluation";
  left_correct: boolean | null;
  right_correct: boolean | null;
  error: string | null;
}
