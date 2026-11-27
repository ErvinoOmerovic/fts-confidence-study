import {
  Alert,
  Badge,
  Button,
  Code,
  Divider,
  Grid,
  Group,
  Modal,
  Progress,
  Select,
  SimpleGrid,
  Stack,
  Text,
  TextInput,
  ThemeIcon,
  Title,
} from "@mantine/core";
import { notifications } from "@mantine/notifications";
import {
  IconAlertTriangle,
  IconCalendar,
  IconChartBar,
  IconClock,
  IconDatabase,
  IconGavel,
  IconSearch,
  IconSparkles,
  IconTrash,
  type Icon,
} from "@tabler/icons-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { rowSeed, type RunGroupSummary } from "../../../lib/metrics";
import { variantLabel } from "../../../lib/seeds";
import type { AnalysisRunSummary, SampleRow } from "../../../lib/types";
import { API } from "../../../lib/api";
import { deleteJson } from "../../../lib/http";
import {
  rowsForRun,
  rowsForRunCombo,
  runCoverage,
  runOverviewStats,
} from "../runOverview";

interface RunOverviewModalProps {
  /** The runs of one combination, one or more per seed. */
  group: RunGroupSummary | null;
  rows: SampleRow[];
  runSummaries: AnalysisRunSummary[] | null;
  summaryError: string | null;
  onClose: () => void;
  onDeleted: () => void;
}

export function RunOverviewModal({
  group,
  rows,
  runSummaries,
  summaryError,
  onClose,
  onDeleted,
}: RunOverviewModalProps) {
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [confirmation, setConfirmation] = useState("");
  const [deleting, setDeleting] = useState(false);
  const [selectedRunId, setSelectedRunId] = useState<number | null>(null);

  if (!group) return null;

  const runId =
    selectedRunId !== null && group.runIds.includes(selectedRunId) ? selectedRunId : group.runId;
  const combo = { ...group, runId };
  const summary = runSummaries?.find((run) => run.run_id === runId) ?? null;
  const runRows = rowsForRunCombo(rows, group, runId);
  const runSeed = runRows.length ? rowSeed(runRows[0]) : summary?.seed;
  const stats = runOverviewStats(runRows);
  const strictAccuracy = runRows.length ? stats.strictCorrect / runRows.length : 0;
  const accuracy = runRows.length ? stats.correct / runRows.length : 0;
  const completeRunStats = runOverviewStats(rowsForRun(rows, runId));
  const coverage = runCoverage(runRows.length, summary);
  const range = summary
    ? `${summary.sample_start.toLocaleString()}–${formatRangeEnd(summary)}`
    : "Not available";

  const closeDeleteConfirmation = () => {
    if (deleting) return;
    setDeleteOpen(false);
    setConfirmation("");
  };

  const closeOverview = () => {
    closeDeleteConfirmation();
    onClose();
  };

  const removeRun = async () => {
    if (confirmation !== String(combo.runId)) return;
    setDeleting(true);
    try {
      await deleteJson<{ run_id: number; deleted: boolean }>(
        API.run(combo.runId),
        "Could not delete run"
      );
      notifications.show({
        color: "teal",
        title: "Run deleted",
        message: `Run #${combo.runId} was permanently deleted.`,
      });
      setDeleteOpen(false);
      setConfirmation("");
      onClose();
      onDeleted();
    } catch (caught) {
      notifications.show({
        color: "red",
        title: "Deletion failed",
        message: caught instanceof Error ? caught.message : "Try again.",
      });
    } finally {
      setDeleting(false);
    }
  };

  return (
    <>
      <Modal
        opened
        onClose={closeOverview}
        size="lg"
        centered
        title={
          <Group gap="xs">
            <Title order={3}>Run overview</Title>
            <Badge variant="light" color="gray">#{combo.runId}</Badge>
          </Group>
        }
      >
        <Stack gap="lg">
          <Group justify="space-between" align="flex-start">
            <Stack gap={4}>
              <Text fw={700}>{combo.model}</Text>
              <Text size="sm" c="dimmed">
                {variantLabel(combo.benchmark, combo.modulation, runSeed)}
              </Text>
            </Stack>
            {group.runIds.length > 1 && (
              <Select
                size="xs"
                w={200}
                label={`${group.runIds.length} runs · ${group.seeds} seed${group.seeds === 1 ? "" : "s"}`}
                data={group.runIds.map((id) => ({
                  value: String(id),
                  label: runOptionLabel(id, rows),
                }))}
                value={String(runId)}
                onChange={(value) => value && setSelectedRunId(Number(value))}
                allowDeselect={false}
              />
            )}
          </Group>

          {summaryError && (
            <Alert color="yellow" icon={<IconAlertTriangle size={16} />}>
              Benchmark coverage and run metadata could not be loaded.
            </Alert>
          )}

          <Stack gap="xs">
            <Group justify="space-between" align="flex-end">
              <div>
                <Text size="sm" fw={600}>Benchmark coverage</Text>
                <Text size="xs" c="dimmed">
                  {coverage.total == null
                    ? `${runRows.length.toLocaleString()} evaluated samples`
                    : `${runRows.length.toLocaleString()} of ${coverage.total.toLocaleString()} samples`}
                </Text>
              </div>
              <Text fw={700}>
                {coverage.fraction == null
                  ? "Total unknown"
                  : formatPercent(coverage.fraction)}
              </Text>
            </Group>
            <Progress value={(coverage.fraction ?? 0) * 100} size="lg" radius="xl" />
          </Stack>

          <SimpleGrid cols={{ base: 2, sm: 3 }} spacing="sm">
            <Stat label="Strict accuracy" value={formatPercent(strictAccuracy)} />
            <Stat label="Adjudicated accuracy" value={formatPercent(accuracy)} tone="teal" />
            <Stat label="Correct" value={stats.correct.toLocaleString()} />
            <Stat label="Strict correct" value={stats.strictCorrect.toLocaleString()} />
            <Stat label="Incorrect" value={stats.incorrect.toLocaleString()} tone="red" />
            <Stat
              label="Errors"
              value={`${stats.errors} (${formatPercent(stats.errorRate)})`}
              tone={stats.errors ? "red" : undefined}
            />
          </SimpleGrid>

          <Divider />

          <Grid gutter="md">
            <Grid.Col span={{ base: 12, sm: 6 }}>
              <Meta icon={IconClock} label="Average duration" value={`${stats.avgTime.toFixed(2)} s / sample`} />
              <Meta
                icon={IconChartBar}
                label="Average token usage"
                value={
                  stats.avgTokens == null
                    ? "Not recorded"
                    : `${Math.round(stats.avgTokens).toLocaleString()} / sample`
                }
              />
            </Grid.Col>
            <Grid.Col span={{ base: 12, sm: 6 }}>
              <Meta icon={IconDatabase} label="Sample range" value={range} />
              <Meta icon={IconCalendar} label="Started" value={formatDate(summary?.time_start)} />
            </Grid.Col>
          </Grid>

          <Divider />

          <SimpleGrid cols={{ base: 1, sm: 2 }} spacing="md">
            <Meta
              icon={IconChartBar}
              label="Run input tokens"
              value={
                completeRunStats.totalPromptTokens == null
                  ? "Not recorded"
                  : completeRunStats.totalPromptTokens.toLocaleString()
              }
            />
            <Meta
              icon={IconChartBar}
              label="Run output tokens"
              value={
                completeRunStats.totalCompletionTokens == null
                  ? "Not recorded"
                  : completeRunStats.totalCompletionTokens.toLocaleString()
              }
            />
          </SimpleGrid>

          <SimpleGrid cols={{ base: 1, sm: 2 }} spacing="lg">
            <RunSignal
              icon={IconGavel}
              label="judge output"
              value={formatFraction(stats.judged, runRows.length)}
            />
            <RunSignal
              icon={IconSparkles}
              label="reasoning"
              value={formatFraction(stats.reasoning, runRows.length)}
            />
          </SimpleGrid>

          <Group justify="flex-end">
            <Button
              color="red"
              variant="light"
              leftSection={<IconTrash size={16} />}
              onClick={() => setDeleteOpen(true)}
            >
              Delete run
            </Button>
            <Button
              component={Link}
              to={`/analysis?run=${combo.runId}`}
              leftSection={<IconSearch size={16} />}
            >
              Inspect samples
            </Button>
          </Group>
        </Stack>
      </Modal>

      <Modal
        opened={deleteOpen}
        onClose={closeDeleteConfirmation}
        title="Delete run?"
        centered
      >
        <Stack>
          <Alert color="red" icon={<IconAlertTriangle size={18} />}>
            This permanently deletes run #{combo.runId}, including all of its
            results, judgements, reviews, and diagnostics. This cannot be undone.
          </Alert>
          <Text size="sm">
            Type <Code>{combo.runId}</Code> to confirm.
          </Text>
          <TextInput
            aria-label="Confirm run ID"
            value={confirmation}
            onChange={(event) => setConfirmation(event.currentTarget.value)}
            disabled={deleting}
          />
          <Group justify="flex-end">
            <Button variant="default" onClick={closeDeleteConfirmation} disabled={deleting}>
              Cancel
            </Button>
            <Button
              color="red"
              leftSection={<IconTrash size={16} />}
              disabled={confirmation !== String(combo.runId)}
              loading={deleting}
              onClick={() => void removeRun()}
            >
              Delete run
            </Button>
          </Group>
        </Stack>
      </Modal>
    </>
  );
}

function runOptionLabel(runId: number, rows: SampleRow[]): string {
  const row = rows.find((item) => item.run_id === runId);
  return row ? `#${runId} · seed ${rowSeed(row)}` : `#${runId}`;
}

function Stat({ label, value, tone }: { label: string; value: string; tone?: "teal" | "red" }) {
  return (
    <Stack gap={2} pl="sm" style={{ borderLeft: "2px solid var(--mantine-color-default-border)" }}>
      <Text size="xs" c="dimmed" fw={600}>{label}</Text>
      <Text fw={700} c={tone} size="lg" lh={1.2}>{value}</Text>
    </Stack>
  );
}

function RunSignal({ icon: IconComponent, label, value }: { icon: Icon; label: string; value: string }) {
  return (
    <Group gap={7} wrap="nowrap" align="flex-start">
      <IconComponent size={16} stroke={1.8} color="var(--mantine-color-dimmed)" aria-hidden />
      <Stack gap={2}>
        <Text size="xs" c="dimmed">{label}</Text>
        <Text size="sm" fw={600}>{value}</Text>
      </Stack>
    </Group>
  );
}

function Meta({ icon: Icon, label, value }: { icon: typeof IconClock; label: string; value: string }) {
  return (
    <Group wrap="nowrap" align="flex-start" mb="md">
      <ThemeIcon variant="light" color="gray" size="lg"><Icon size={17} /></ThemeIcon>
      <div>
        <Text size="xs" c="dimmed">{label}</Text>
        <Text size="sm" fw={600}>{value}</Text>
      </div>
    </Group>
  );
}

function formatPercent(value: number): string {
  return `${(value * 100).toFixed(1)}%`;
}

function formatFraction(value: number, total: number): string {
  return `${value}/${total} (${formatPercent(total ? value / total : 0)})`;
}

function formatRangeEnd(summary: AnalysisRunSummary): string {
  const exclusiveEnd = summary.sample_end ?? summary.benchmark_size;
  return exclusiveEnd == null
    ? "end"
    : Math.max(summary.sample_start, exclusiveEnd - 1).toLocaleString();
}

function formatDate(value: string | null | undefined): string {
  if (!value) return "Not available";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}
