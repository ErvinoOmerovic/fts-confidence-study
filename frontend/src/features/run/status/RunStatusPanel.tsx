import {
  Accordion,
  ActionIcon,
  Alert,
  Badge,
  Box,
  Card,
  Code,
  Group,
  Progress,
  ScrollArea,
  Stack,
  Table,
  Text,
  Title,
  Tooltip,
} from "@mantine/core";
import {
  IconCheck,
  IconLoader2,
  IconPlayerStop,
  IconX,
  type Icon,
} from "@tabler/icons-react";
import { useEffect, useState } from "react";
import { API } from "../../../lib/api";
import { deleteJson } from "../../../lib/http";
import type { CurrentItem, RunJob } from "../../../lib/types";
import { useRunStatus } from "./RunStatusContext";
import { estimateRunCompletion, formatEstimatedDuration } from "./runEstimate";
import { variantLabel } from "../../../lib/seeds";
import { describeSeeds } from "../chain/chainSteps";

const STATE_COLOR: Record<string, string> = {
  idle: "gray",
  queued: "yellow",
  running: "blue",
  done: "teal",
  error: "red",
  cancelled: "gray",
};

function formatRange(start: number, end: number | null) {
  return `${start.toLocaleString()}-${end === null ? "end" : end.toLocaleString()}`;
}

export function RunStatusPanel() {
  const { status, error, refresh } = useRunStatus();
  const [cancelError, setCancelError] = useState<string | null>(null);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const displayedJob = status?.active ?? status?.last_finished ?? null;

  async function cancelQueued(jobId: string) {
    setCancelError(null);
    try {
      await deleteJson<unknown>(API.queuedRun(jobId), "Queued run could not be cancelled");
    } catch (requestError) {
      setCancelError(String(requestError));
    }
    await refresh();
  }

  return (
    <Stack gap="lg">
      <Group justify="space-between" align="flex-end">
        <Title order={4}>Run Status</Title>
      </Group>

      {error && <Alert color="red">{error}</Alert>}
      {cancelError && <Alert color="red">{cancelError}</Alert>}
      {status && (
        <>
          {displayedJob ? (
            <JobDetails job={displayedJob} />
          ) : (
            <Card shadow="none" py="sm">
              <Text size="sm" c="dimmed">No active or completed run yet.</Text>
            </Card>
          )}

          {status.queued.length === 0 ? (
            <Text size="sm" c="dimmed">No runs are waiting.</Text>
          ) : (
            <Card shadow="none">
              <Title order={5} mb="sm">Queued Runs</Title>
              <ScrollArea type="auto" offsetScrollbars>
                <Table striped highlightOnHover miw={760}>
                  <Table.Thead>
                    <Table.Tr><Table.Th>#</Table.Th><Table.Th>Provider</Table.Th><Table.Th>Models</Table.Th><Table.Th>Benchmarks</Table.Th><Table.Th>Modulations</Table.Th><Table.Th>Seeds</Table.Th><Table.Th>Range</Table.Th><Table.Th /></Table.Tr>
                  </Table.Thead>
                  <Table.Tbody>
                    {status.queued.map((job) => (
                      <Table.Tr key={job.job_id}>
                        <Table.Td>{job.position}</Table.Td>
                        <Table.Td>{job.config.provider}</Table.Td>
                        <Table.Td>{job.config.models.join(", ")}</Table.Td>
                        <Table.Td>{job.config.benchmarks.join(", ")}</Table.Td>
                        <Table.Td>{job.config.modulations.join(", ")}</Table.Td>
                        <Table.Td>{describeSeeds(job.config)}</Table.Td>
                        <Table.Td>{formatRange(job.config.sample_start, job.config.sample_end)}</Table.Td>
                        <Table.Td>
                          <Tooltip label="Cancel queued run">
                            <ActionIcon
                              variant="subtle"
                              color="gray"
                              aria-label={`Cancel queued run ${job.position}`}
                              onClick={() => void cancelQueued(job.job_id)}
                            >
                              <IconX size={15} />
                            </ActionIcon>
                          </Tooltip>
                        </Table.Td>
                      </Table.Tr>
                    ))}
                  </Table.Tbody>
                </Table>
              </ScrollArea>
            </Card>
          )}
        </>
      )}
    </Stack>
  );
}

function JobDetails({ job }: { job: RunJob }) {
  const overallPct = job.overall?.total ? job.overall.completed / job.overall.total : 0;
  const combinations = activeCombinations(job);
  const estimate = estimateRunCompletion(job);
  return (
    <>
      <Card shadow="none">
        <Stack gap="lg">
          <RunState job={job} />

          {job.overall && (
            <Box>
              <Title order={5} mb="sm">Overall Progress</Title>
              <Progress value={overallPct * 100} size="md" radius="sm" color="prism" striped={job.state === "running"} animated={job.state === "running"} />
              <Group justify="space-between" mt="xs">
                <Text size="sm">{job.overall.completed.toLocaleString()} / {job.overall.total.toLocaleString()} samples</Text>
                <Text size="sm" fw={600}>{(overallPct * 100).toFixed(1)}%</Text>
              </Group>
              {job.state === "running" && (
                <Group justify="space-between" mt="sm" gap="xs">
                  <Text size="sm" c="dimmed">Estimated time remaining</Text>
                  {estimate ? (
                    <Text size="sm" fw={600}>
                      {formatEstimatedDuration(estimate.remainingSeconds)}
                      {" · "}
                      <Text component="span" c="dimmed" fw={400}>
                        around {estimate.completionTime.toLocaleTimeString(undefined, {
                          hour: "2-digit",
                          minute: "2-digit",
                        })}
                      </Text>
                    </Text>
                  ) : (
                    <Text size="sm" c="dimmed">Calculating after a few samples…</Text>
                  )}
                </Group>
              )}
            </Box>
          )}

          <RunMetadata job={job} />

          {combinations.length > 0 && (
            <Box>
              <Group justify="space-between" align="baseline" mb="sm">
                <Title order={5}>
                  {combinations.length === 1 ? "Current Combination" : "Active Combinations"}
                </Title>
                {combinations.length > 1 && (
                  <Text size="xs" c="dimmed">{combinations.length} in flight</Text>
                )}
              </Group>
              <Stack gap="sm">
                {combinations.map((combination) => (
                  <CombinationProgress
                    key={combination.key ?? `${combination.benchmark}|${combination.modulation}|${combination.seed}|${combination.model}`}
                    combination={combination}
                    running={job.state === "running"}
                    showBenchmarkProgress={combinations.length === 1}
                  />
                ))}
              </Stack>
            </Box>
          )}

          {job.config.diagnostic_capture && (
            <DiagnosticTrace events={job.diagnostic_events ?? []} />
          )}
        </Stack>
      </Card>
    </>
  );
}

function DiagnosticTrace({
  events,
}: {
  events: NonNullable<RunJob["diagnostic_events"]>;
}) {
  return (
    <Accordion variant="contained">
      <Accordion.Item value="diagnostics">
        <Accordion.Control>
          <Group gap="xs">
            <Text fw={600}>Diagnostics</Text>
            <Text size="xs" c="dimmed">
              {events.length} recent {events.length === 1 ? "event" : "events"}
            </Text>
          </Group>
        </Accordion.Control>
        <Accordion.Panel>
          {events.length === 0 ? (
            <Text size="sm" c="dimmed">Waiting for the first diagnostic event…</Text>
          ) : (
            <Stack gap="xs">
              {events.slice().reverse().map((event) => (
                <Card key={event.sequence} withBorder p="sm">
                  <Group justify="space-between" align="flex-start" wrap="nowrap">
                    <Group gap="xs">
                      <Badge
                        color={
                          event.level === "error"
                            ? "red"
                            : event.level === "warning"
                              ? "yellow"
                              : "blue"
                        }
                        variant="light"
                      >
                        {event.stage.replaceAll("_", " ")}
                      </Badge>
                      {event.sample_index !== null && <Code>sample {event.sample_index}</Code>}
                      {event.run_id !== null && <Code>run #{event.run_id}</Code>}
                    </Group>
                    <Text size="xs" c="dimmed" ff="monospace">
                      {event.duration_seconds === null
                        ? new Date(event.timestamp).toLocaleTimeString()
                        : `${event.duration_seconds.toFixed(2)}s`}
                    </Text>
                  </Group>
                  {Object.keys(event.payload).length > 0 && (
                    <Code
                      block
                      mt="xs"
                      style={{ maxHeight: 180, overflow: "auto", whiteSpace: "pre-wrap" }}
                    >
                      {JSON.stringify(event.payload, null, 2)}
                    </Code>
                  )}
                </Card>
              ))}
            </Stack>
          )}
        </Accordion.Panel>
      </Accordion.Item>
    </Accordion>
  );
}

function activeCombinations(job: RunJob): CurrentItem[] {
  const running = Object.values(job.combinations ?? {});
  if (running.length === 0) return job.current ? [job.current] : [];
  return running.sort((a, b) =>
    `${a.benchmark}${a.modulation}${a.seed ?? ""}${a.model}`.localeCompare(
      `${b.benchmark}${b.modulation}${b.seed ?? ""}${b.model}`,
    ),
  );
}

function CombinationProgress({
  combination,
  running,
  showBenchmarkProgress,
}: {
  combination: CurrentItem;
  running: boolean;
  showBenchmarkProgress: boolean;
}) {
  const itemPct = combination.total ? combination.item / combination.total : 0;
  const benchmarkPct = combination.benchmark_total
    ? ((combination.sample_start ?? 0) + combination.item) /
      combination.benchmark_total
    : 0;
  return (
    <Box>
      <Progress value={itemPct * 100} color="prism" size="sm" radius="sm" striped={running} animated={running} />
      <Text size="xs" c="dimmed" mt="xs">
        {variantLabel(combination.benchmark, combination.modulation, combination.seed)} · {combination.model}: {combination.item} / {combination.total}
      </Text>
      {showBenchmarkProgress && combination.benchmark_total !== null && (
        <>
          <Progress value={benchmarkPct * 100} color="teal" size="xs" radius="sm" mt="sm" />
          <Text size="xs" c="dimmed" mt="xs">
            Benchmark progress through selected run: {((combination.sample_start ?? 0) + combination.item).toLocaleString()} / {combination.benchmark_total.toLocaleString()} questions
          </Text>
        </>
      )}
    </Box>
  );
}

function RunState({ job }: { job: RunJob }) {
  const stateIcon =
    job.state === "running"
      ? IconLoader2
      : job.state === "done"
        ? IconCheck
        : job.state === "error"
          ? IconX
          : IconPlayerStop;

  return (
    <Group justify="space-between" align="center" gap="sm">
      <Group gap="xs">
        <StatusMeta
          icon={stateIcon}
          color={STATE_COLOR[job.state]}
          value={job.state}
          prominent
        />
        {job.message && <Text size="sm">{job.message}</Text>}
      </Group>
      <RunTiming job={job} />
    </Group>
  );
}

function RunMetadata({ job }: { job: RunJob }) {
  const items = [
    ["Provider", job.config.provider],
    ["Model", job.config.models.join(", ")],
    ["Benchmark", job.config.benchmarks.join(", ")],
    ["Range", formatRange(job.config.sample_start, job.config.sample_end)],
    ["Execution", job.config.parallel ? `${job.config.parallel_workers} concurrent` : "Sequential"],
  ];

  return (
    <Group gap="lg" wrap="wrap">
      {items.map(([label, value]) => (
        <Text key={label} size="sm">
          <Text component="span" c="dimmed">{label}: </Text>
          <Text component="span" fw={600}>{value}</Text>
        </Text>
      ))}
    </Group>
  );
}

function StatusMeta({
  icon: IconComponent,
  color,
  value,
  prominent = false,
}: {
  icon: Icon;
  color: string;
  value: string;
  prominent?: boolean;
}) {
  return (
    <Group gap={6} wrap="nowrap">
      <IconComponent
        className={IconComponent === IconLoader2 ? "prism-status-spinner" : undefined}
        size={prominent ? 16 : 14}
        stroke={1.8}
        color={`var(--mantine-color-${color}-6)`}
        aria-hidden
      />
      <Text
        size={prominent ? "sm" : "xs"}
        fw={700}
        c={color}
        tt="capitalize"
        style={{ whiteSpace: "nowrap" }}
      >
        {value}
      </Text>
    </Group>
  );
}

function RunTiming({ job }: { job: RunJob }) {
  const startedAt = parseTimestamp(job.started_at);
  const endedAt = parseTimestamp(job.finished_at) ?? new Date();
  const updatedAt = parseTimestamp(job.last_update);
  const elapsed = startedAt ? formatElapsed(startedAt, endedAt) : null;

  return (
    <Text size="xs" c="dimmed" title={job.last_update ?? undefined} ta="right">
      {startedAt && `Started ${startedAt.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" })}`}
      {elapsed && ` · ${elapsed} elapsed`}
      {updatedAt && ` · updated ${formatRelativeTime(updatedAt)} ago`}
    </Text>
  );
}

function parseTimestamp(value: string | null) {
  if (!value) return null;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
}

function formatElapsed(start: Date, end: Date) {
  const totalMinutes = Math.max(0, Math.round((end.getTime() - start.getTime()) / 60_000));
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  if (hours > 0) return `${hours}h ${minutes}m`;
  return `${minutes}m`;
}

function formatRelativeTime(value: Date) {
  const seconds = Math.max(0, Math.round((Date.now() - value.getTime()) / 1_000));
  if (seconds < 60) return `${seconds}s`;
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m`;
  return `${Math.floor(minutes / 60)}h`;
}
