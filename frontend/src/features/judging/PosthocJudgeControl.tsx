import { invalidateEvaluationData } from "../../lib/evaluationCache";
import {
  Alert,
  Button,
  Group,
  Loader,
  Modal,
  NumberInput,
  Paper,
  Progress,
  SegmentedControl,
  Select,
  Stack,
  Text,
} from "@mantine/core";
import {
  IconAlertCircle,
  IconCheck,
  IconPlayerStop,
  IconScale,
} from "@tabler/icons-react";
import { useEffect, useState } from "react";
import { notifications } from "@mantine/notifications";
import { API } from "../../lib/api";
import { MAX_PARALLEL_WORKERS } from "../../lib/evaluationConfig";
import { formatThrownError, isAbortError } from "../../lib/errors";
import { getJson, postJson } from "../../lib/http";
import { useAsyncPolling } from "../../lib/useAsyncPolling";
import type { PosthocJudgeDefinition, PosthocJudgeJob } from "../../lib/types";

const JUDGE_JOB_STORAGE_PREFIX = "prism.judge-job.";

/** One selectable set of stored failures, counted by the calling page. */
export interface JudgeScopeOption {
  value: string;
  label: string;
  apiScope: "all_failures" | "format_errors" | "selected";
  count: number;
  resultIds?: number[];
}

/**
 * Judge stored predictions again without calling the evaluated model, so that
 * answers rejected only by the deterministic parser can still be recovered.
 */
export function PosthocJudgeControl({
  runId,
  title,
  scopes,
  quickScope,
  onCompleted,
}: {
  runId: number;
  title: string;
  scopes: JudgeScopeOption[];
  quickScope?: { value: string; label: string };
  onCompleted: () => Promise<void>;
}) {
  const [opened, setOpened] = useState(false);
  const [judges, setJudges] = useState<PosthocJudgeDefinition[]>([]);
  const [judge, setJudge] = useState<string | null>(null);
  const [job, setJob] = useState<PosthocJudgeJob | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loadingJudges, setLoadingJudges] = useState(false);
  const [judgesLoaded, setJudgesLoaded] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [stopping, setStopping] = useState(false);
  const [parallel, setParallel] = useState(false);
  const [parallelWorkers, setParallelWorkers] = useState(5);
  const [scopeValue, setScopeValue] = useState(scopes[0]?.value ?? "all_failures");

  const storageKey = `${JUDGE_JOB_STORAGE_PREFIX}run.${runId}`;
  const scope = scopes.find((item) => item.value === scopeValue) ?? scopes[0];
  const candidateCount = scope?.count ?? 0;
  const quickCount =
    scopes.find((item) => item.value === quickScope?.value)?.count ?? 0;
  const selectedJudge = judges.find((item) => item.name === judge);
  const parallelAvailable = selectedJudge?.provider === "openrouter";
  const active = job?.state === "queued" || job?.state === "running";
  const stopRequested = active && job?.message === "Stopping post-hoc judging";
  const progress =
    job && job.total > 0
      ? (job.completed / job.total) * 100
      : job?.state === "done"
        ? 100
        : 0;

  const statusLabel = active
    ? `Judging ${job.completed}/${job.total}`
    : job?.state === "done"
      ? "Last judging completed"
      : job?.state === "error"
        ? "Last judging failed"
        : job?.state === "stopped"
          ? "Last judging stopped"
          : "Judge failures";
  const statusColor = active
    ? "blue"
    : job?.state === "error" || job?.state === "stopped"
      ? "red"
      : job
        ? "teal"
        : undefined;
  const statusIconColor = statusColor
    ? `var(--mantine-color-${statusColor}-6)`
    : undefined;
  const statusIcon = active ? (
    <Loader size={14} color={statusIconColor} />
  ) : job?.state === "done" ? (
    <IconCheck size={15} color={statusIconColor} />
  ) : job?.state === "error" ? (
    <IconAlertCircle size={15} color={statusIconColor} />
  ) : job?.state === "stopped" ? (
    <IconPlayerStop size={15} color={statusIconColor} />
  ) : (
    <IconScale size={15} />
  );

  useEffect(() => {
    const controller = new AbortController();
    const jobId = window.localStorage.getItem(storageKey);
    setJob(null);
    setError(null);
    if (!jobId) return () => controller.abort();

    getJson<PosthocJudgeJob>(
      API.judgeJob(jobId),
      "Last judge evaluation could not be loaded",
      { signal: controller.signal }
    )
      .then(setJob)
      .catch((reason) => {
        if (isAbortError(reason)) return;
        window.localStorage.removeItem(storageKey);
        setError(formatThrownError(reason));
      });
    return () => controller.abort();
  }, [storageKey]);

  useEffect(() => {
    if (!opened || judgesLoaded || loadingJudges) return;
    setLoadingJudges(true);
    getJson<PosthocJudgeDefinition[]>(
      API.judges,
      "Judge definitions could not be loaded"
    )
      .then((definitions) => {
        setJudges(definitions);
        setJudge((current) => current ?? definitions[0]?.name ?? null);
        setError(null);
      })
      .catch((reason) => setError(formatThrownError(reason)))
      .finally(() => {
        setLoadingJudges(false);
        setJudgesLoaded(true);
      });
  }, [judgesLoaded, loadingJudges, opened]);

  useAsyncPolling(
    async () => {
      if (!job) return;
      try {
        const next = await getJson<PosthocJudgeJob>(
          API.judgeJob(job.job_id),
          "Judge progress could not be loaded"
        );
        setJob(next);
        if (next.state === "done" || next.state === "stopped") {
          if (next.state === "done") {
            notifications.show({
              color: "teal",
              title: "Judging completed",
              message: `${next.completed.toLocaleString()} of ${next.total.toLocaleString()} samples judged.`,
            });
          }
          invalidateEvaluationData();
          await onCompleted();
        }
      } catch (reason) {
        setError(formatThrownError(reason));
      }
    },
    { enabled: active, intervalMs: 1000 }
  );

  async function start() {
    if (!judge || !scope) return;
    setSubmitting(true);
    setError(null);
    try {
      const started = await postJson<PosthocJudgeJob>(
        API.judgeRun(runId),
        {
          judge,
          scope: scope.apiScope,
          result_ids: scope.apiScope === "selected" ? (scope.resultIds ?? []) : null,
          parallel: parallelAvailable && parallel,
          parallel_workers: parallelWorkers,
        },
        "Post-hoc judging could not be started"
      );
      setJob(started);
      window.localStorage.setItem(storageKey, started.job_id);
      if (started.state === "done" || started.state === "stopped") {
        invalidateEvaluationData();
        await onCompleted();
      }
    } catch (reason) {
      setError(formatThrownError(reason));
    } finally {
      setSubmitting(false);
    }
  }

  async function stop() {
    if (!job || !active) return;
    setStopping(true);
    setError(null);
    try {
      const next = await postJson<PosthocJudgeJob>(
        API.stopJudgeJob(job.job_id),
        {},
        "Judge evaluation could not be stopped"
      );
      setJob(next);
      if (next.state === "stopped") {
        invalidateEvaluationData();
        await onCompleted();
      }
    } catch (reason) {
      setError(formatThrownError(reason));
    } finally {
      setStopping(false);
    }
  }

  return (
    <>
      <Button
        size="xs"
        variant="default"
        c={statusIconColor}
        leftSection={statusIcon}
        onClick={() => {
          setJudgesLoaded(false);
          setOpened(true);
        }}
      >
        {statusLabel}
      </Button>
      {quickScope && (
        <Button
          size="xs"
          variant="default"
          leftSection={<IconScale size={15} />}
          disabled={quickCount === 0 || active}
          onClick={() => {
            setScopeValue(quickScope.value);
            setJudgesLoaded(false);
            setOpened(true);
          }}
        >
          {quickScope.label}
        </Button>
      )}
      <Modal opened={opened} onClose={() => setOpened(false)} title={title} centered>
        <Stack>
          <Text size="sm" c="dimmed">
            This evaluates the stored predictions only. The original model is not
            called again, and its deterministic verdict remains preserved.
          </Text>
          <Paper withBorder p="sm">
            <Group justify="space-between">
              <Text size="sm">Eligible unjudged failures</Text>
              <Text fw={700}>{candidateCount}</Text>
            </Group>
          </Paper>
          <Select
            label="Scope"
            description="Choose exactly which stored strict failures to send."
            value={scope?.value ?? null}
            onChange={(value) => setScopeValue(value ?? scopes[0]?.value ?? "")}
            disabled={active}
            data={scopes.map((item) => ({
              value: item.value,
              label: `${item.label} (${item.count})`,
            }))}
          />
          <Select
            label="Judge"
            data={judges.map((item) => ({
              value: item.name,
              label: `${item.name} · ${item.provider}/${item.model}`,
            }))}
            value={judge}
            onChange={(value) => {
              setJudge(value);
              if (judges.find((item) => item.name === value)?.provider !== "openrouter") {
                setParallel(false);
              }
            }}
            disabled={active}
            searchable
            nothingFoundMessage="No configured judges"
          />
          <SegmentedControl
            fullWidth
            data={[
              { label: "Sequential", value: "sequential" },
              {
                label: "Parallel",
                value: "parallel",
                disabled: !parallelAvailable,
              },
            ]}
            value={parallel ? "parallel" : "sequential"}
            onChange={(value) => setParallel(value === "parallel")}
            disabled={active}
          />
          {parallel && parallelAvailable && (
            <NumberInput
              label="Concurrent judge requests"
              description="Each eligible failure is judged exactly once."
              min={1}
              max={MAX_PARALLEL_WORKERS}
              value={parallelWorkers}
              onChange={(value) => setParallelWorkers(Math.max(1, Number(value) || 1))}
              disabled={active}
            />
          )}
          {error && <Alert color="red">{error}</Alert>}
          {job && (
            <Paper withBorder p="sm">
              <Group justify="space-between" mb="xs">
                <Text size="sm" fw={650}>
                  {job.message}
                </Text>
                <Text size="xs" c="dimmed">
                  {job.completed}/{job.total}
                </Text>
              </Group>
              <Progress value={progress} animated={active} />
              <Group gap="md" mt="xs">
                <Text size="xs" c="teal">
                  Accepted {job.accepted}
                </Text>
                <Text size="xs">Rejected {job.rejected}</Text>
                <Text size="xs" c={job.errors ? "red" : "dimmed"}>
                  Errors {job.errors}
                </Text>
              </Group>
            </Paper>
          )}
          <Group justify="flex-end">
            <Button variant="default" onClick={() => setOpened(false)}>
              Close
            </Button>
            {active && (
              <Button
                color="red"
                variant="outline"
                leftSection={<IconPlayerStop size={16} />}
                loading={stopping}
                disabled={stopRequested}
                onClick={() => void stop()}
              >
                {stopRequested ? "Stop requested" : "Stop evaluation"}
              </Button>
            )}
            {!active && (
              <Button
                leftSection={<IconScale size={16} />}
                loading={submitting}
                disabled={!judge || candidateCount === 0}
                onClick={() => void start()}
              >
                Judge {candidateCount} failure{candidateCount === 1 ? "" : "s"}
              </Button>
            )}
          </Group>
        </Stack>
      </Modal>
    </>
  );
}
