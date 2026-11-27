import {
  Alert,
  Badge,
  Button,
  Card,
  Checkbox,
  Grid,
  Group,
  MultiSelect,
  Modal,
  NumberInput,
  ScrollArea,
  SegmentedControl,
  Select,
  Stack,
  Table,
  Text,
  Title,
} from "@mantine/core";
import { notifications } from "@mantine/notifications";
import { IconAlertTriangle, IconMoodSmile, IconRefresh } from "@tabler/icons-react";
import { useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { DimensionLabel } from "../../../components/DimensionLabel";
import { EmptyState } from "../../../components/EmptyState";
import { Stat } from "../../../components/Stats";
import { API } from "../../../lib/api";
import { MAX_PARALLEL_WORKERS } from "../../../lib/evaluationConfig";
import { postJson } from "../../../lib/http";
import type { SampleRow } from "../../../lib/types";
import { SortableTh } from "../components/SortableTh";
import { TablePagination } from "../components/TablePagination";
import { errorTypeLabel } from "../format";
import { clampPage, DEFAULT_TABLE_PAGE_SIZE, paginate } from "../pagination";
import { SeedTag } from "../../../components/SeedTag";

type ErrorSortKey = "runId" | "index" | "benchmark" | "model" | "type";

export function ErrorsPanel({ rows }: { rows: SampleRow[] }) {
  const navigate = useNavigate();
  const errorRows = useMemo(() => rows.filter((r) => r.error_type), [rows]);
  const errorTypes = useMemo(
    () => [...new Set(errorRows.map((r) => r.error_type ?? "unknown"))].sort(),
    [errorRows]
  );
  const [type, setType] = useState<string | null>(null);
  const [rerunTypes, setRerunTypes] = useState<string[]>(["provider_error"]);
  const [rerunErr, setRerunErr] = useState<string | null>(null);
  const [rerunning, setRerunning] = useState(false);
  const rerunInFlight = useRef(false);
  const [parallelRerun, setParallelRerun] = useState(false);
  const [parallelWorkers, setParallelWorkers] = useState(5);
  const [rerunRequest, setRerunRequest] = useState<{ ids: number[]; label: string } | null>(null);
  const [selectedResultIds, setSelectedResultIds] = useState<Set<number>>(new Set());
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(DEFAULT_TABLE_PAGE_SIZE);
  const [sort, setSort] = useState<{ key: ErrorSortKey; dir: "asc" | "desc" }>({
    key: "runId",
    dir: "asc",
  });

  const shown = useMemo(
    () =>
      errorRows.filter((r) => !type || r.error_type === type),
    [errorRows, type]
  );

  const sortedShown = useMemo(() => {
    const sorted = [...shown];
    sorted.sort((a, b) => {
      const values = {
        runId: [a.run_id, b.run_id],
        index: [a.index, b.index],
        benchmark: [a.benchmark, b.benchmark],
        model: [a.model, b.model],
        type: [a.error_type ?? "unknown", b.error_type ?? "unknown"],
      } as const;
      const [left, right] = values[sort.key];
      const comparison =
        typeof left === "number" && typeof right === "number"
          ? left - right
          : String(left).localeCompare(String(right));
      return (sort.dir === "asc" ? comparison : -comparison) || a.result_id - b.result_id;
    });
    return sorted;
  }, [shown, sort]);
  const currentPage = clampPage(page, sortedShown.length, pageSize);
  const paginatedShown = useMemo(
    () => paginate(sortedShown, currentPage, pageSize),
    [sortedShown, currentPage, pageSize]
  );

  const byType = useMemo(() => {
    const counts = new Map<string, number>();
    for (const row of errorRows) {
      const key = row.error_type ?? "unknown";
      counts.set(key, (counts.get(key) ?? 0) + 1);
    }
    return [...counts.entries()].sort((a, b) => b[1] - a[1]);
  }, [errorRows]);

  const byRun = useMemo(() => {
    const counts = new Map<string, {
      count: number;
      runId: number;
      benchmark: string;
      modulation: string;
      seed?: number;
      model: string;
    }>();
    for (const row of errorRows) {
      const key = `${row.run_id}|${row.benchmark}|${row.modulation}|${row.model}`;
      const current = counts.get(key) ?? {
        count: 0,
        runId: row.run_id,
        benchmark: row.benchmark,
        modulation: row.modulation,
        seed: row.seed,
        model: row.model,
      };
      current.count += 1;
      counts.set(key, current);
    }
    return [...counts.values()].sort((a, b) => b.count - a.count || a.runId - b.runId);
  }, [errorRows]);
  const affectedRuns = new Set(errorRows.map((r) => r.run_id)).size;
  const errorRate = rows.length === 0 ? 0 : (errorRows.length / rows.length) * 100;

  const rerunRows = useMemo(
    () => errorRows.filter((r) => rerunTypes.includes(r.error_type ?? "unknown")),
    [errorRows, rerunTypes]
  );
  const selectedRows = useMemo(
    () => errorRows.filter((row) => selectedResultIds.has(row.result_id)),
    [errorRows, selectedResultIds]
  );
  const pageResultIds = useMemo(
    () => paginatedShown.map((row) => row.result_id),
    [paginatedShown]
  );
  const selectedPageCount = pageResultIds.filter((id) => selectedResultIds.has(id)).length;
  const allPageSelected = pageResultIds.length > 0 && selectedPageCount === pageResultIds.length;
  const somePageSelected = selectedPageCount > 0 && !allPageSelected;

  function setAllPageSelected(checked: boolean) {
    setSelectedResultIds((current) => {
      const next = new Set(current);
      for (const resultId of pageResultIds) {
        if (checked) next.add(resultId);
        else next.delete(resultId);
      }
      return next;
    });
  }

  function setRowSelected(resultId: number, checked: boolean) {
    setSelectedResultIds((current) => {
      const next = new Set(current);
      if (checked) next.add(resultId);
      else next.delete(resultId);
      return next;
    });
  }

  function toggleSort(key: ErrorSortKey) {
    setPage(1);
    setSort((current) =>
      current.key === key
        ? { key, dir: current.dir === "asc" ? "desc" : "asc" }
        : { key, dir: "asc" }
    );
  }

  async function rerunSelectedErrors(resultIds: number[]) {
    if (resultIds.length === 0 || rerunInFlight.current) return;
    rerunInFlight.current = true;
    setRerunErr(null);
    setRerunning(true);
    try {
      await postJson<unknown>(
        API.rerunErrors,
        {
          result_ids: resultIds,
          parallel: parallelRerun,
          parallel_workers: parallelWorkers,
        },
        "Rerun could not be submitted"
      );
      notifications.show({
        color: "teal",
        title: "Rerun submitted",
        message: `Queued ${resultIds.length.toLocaleString()} sample${resultIds.length === 1 ? "" : "s"} for rerun.`,
      });
      navigate("/run?tab=status");
    } catch (error) {
      setRerunErr(String(error));
    } finally {
      rerunInFlight.current = false;
      setRerunning(false);
    }
  }

  if (errorRows.length === 0) {
    return (
      <EmptyState
        icon={IconMoodSmile}
        title="No provider or format errors"
        body="Every sample in the current selection completed successfully. Try widening the filters or running another evaluation."
        color="teal"
      />
    );
  }

  return (
    <Stack gap="lg">
      <Modal
        opened={rerunRequest !== null}
        onClose={() => setRerunRequest(null)}
        title="Confirm rerun"
        centered
      >
        <Stack>
          <Text>
            {rerunRequest?.label} This submits {rerunRequest?.ids.length.toLocaleString()} model
            {rerunRequest?.ids.length === 1 ? " call" : " calls"} and may use provider credits.
          </Text>
          <SegmentedControl
            fullWidth
            data={[
              { label: "Sequential", value: "sequential" },
              { label: "Parallel", value: "parallel" },
            ]}
            value={parallelRerun ? "parallel" : "sequential"}
            onChange={(value) => setParallelRerun(value === "parallel")}
          />
          {parallelRerun && (
            <NumberInput
              label="Concurrent requests"
              description="OpenRouter only. Each selected sample is still submitted exactly once."
              min={1}
              max={MAX_PARALLEL_WORKERS}
              value={parallelWorkers}
              onChange={(value) => setParallelWorkers(Math.max(1, Number(value) || 1))}
            />
          )}
          <Group justify="flex-end">
            <Button variant="default" disabled={rerunning} onClick={() => setRerunRequest(null)}>Cancel</Button>
            <Button
              leftSection={<IconRefresh size={16} />}
              loading={rerunning}
              disabled={rerunning}
              onClick={() => {
                if (!rerunRequest) return;
                const ids = rerunRequest.ids;
                setRerunRequest(null);
                void rerunSelectedErrors(ids);
              }}
            >
              Rerun {rerunRequest?.ids.length.toLocaleString()} samples
            </Button>
          </Group>
        </Stack>
      </Modal>
      {rerunErr && <Alert color="red">{rerunErr}</Alert>}

      <Grid gutter="md">
        <Grid.Col span={{ base: 12, md: 4 }}>
          <Card h="100%" shadow="none">
            <Title order={5} mb="xs">Error Summary</Title>
            <Group gap="xl" mb="md">
              <Stat label="Errors" value={errorRows.length.toLocaleString()} tone="red" />
              <Stat label="Runs" value={affectedRuns} />
              <Stat label="Rate" value={`${errorRate.toFixed(1)}%`} tone="red" />
            </Group>
            <Stack gap="xs">
              {byType.map(([name, count]) => (
                <Group key={name} justify="space-between">
                  <Text c="red" fw={600}>
                    {errorTypeLabel(name)}
                  </Text>
                  <Text c="dimmed" fw={600}>
                    {count}
                  </Text>
                </Group>
              ))}
            </Stack>
          </Card>
        </Grid.Col>
        <Grid.Col span={{ base: 12, md: 8 }}>
          <Card h="100%" shadow="none">
            <Title order={5} mb="sm">Runs With Errors</Title>
            <Grid gutter={8}>
              {byRun.slice(0, 10).map((item) => (
                <Grid.Col key={`${item.runId}-${item.benchmark}-${item.modulation}-${item.model}`} span={{ base: 12, sm: 6 }}>
                  <Group justify="space-between" wrap="nowrap" gap="xs">
                    <Group gap={5} wrap="nowrap" miw={0}>
                      <Text size="sm" c="dimmed" style={{ flexShrink: 0 }}>#{item.runId} ·</Text>
                      <DimensionLabel value={item.benchmark} dimension="benchmark" />
                      <Text size="sm" c="dimmed">/</Text>
                      <DimensionLabel value={item.modulation} dimension="modulation" />
                      <SeedTag modulation={item.modulation} seed={item.seed} />
                      <Text size="sm" c="dimmed">/</Text>
                      <DimensionLabel value={item.model} dimension="model" />
                    </Group>
                    <Group gap={4} wrap="nowrap" className="prism-error-count">
                      <IconAlertTriangle size={14} stroke={1.8} aria-hidden />
                      <Text size="xs" fw={700}>{item.count}</Text>
                    </Group>
                  </Group>
                </Grid.Col>
              ))}
            </Grid>
          </Card>
        </Grid.Col>
      </Grid>

      <Card shadow="none">
        <Grid gutter="md" align="end" mb="md">
          <Grid.Col span={{ base: 12, md: 4 }}>
            <Select
              label="Error Type"
              data={errorTypes.map((value) => ({ value, label: errorTypeLabel(value) }))}
              value={type}
              onChange={(value) => {
                setType(value);
                setPage(1);
              }}
              clearable
            />
          </Grid.Col>
          <Grid.Col span={{ base: 12, md: 4 }}>
            <MultiSelect
              label="Rerun Error Types"
              data={errorTypes.map((value) => ({ value, label: errorTypeLabel(value) }))}
              value={rerunTypes}
              onChange={setRerunTypes}
              clearable
            />
          </Grid.Col>
          <Grid.Col span={{ base: 12, md: 4 }}>
            <Group justify="flex-end" gap="xs">
              <Button
                variant="default"
                leftSection={<IconRefresh size={16} />}
                loading={rerunning}
                disabled={selectedRows.length === 0}
                onClick={() => setRerunRequest({
                  ids: selectedRows.map((row) => row.result_id),
                  label: "Rerun the selected table samples?",
                })}
              >
                Rerun table selection · {selectedRows.length}
              </Button>
              <Button
                leftSection={<IconRefresh size={16} />}
                loading={rerunning}
                disabled={rerunRows.length === 0}
                onClick={() => setRerunRequest({
                  ids: rerunRows.map((row) => row.result_id),
                  label: "Rerun samples matching the selected error types?",
                })}
              >
                Rerun error types · {rerunRows.length}
              </Button>
            </Group>
          </Grid.Col>
        </Grid>
        <Title order={5} mb="sm">
          Error Samples · {sortedShown.length} rows
        </Title>
        <ScrollArea h={{ base: 380, md: 460 }}>
          <Table
            striped
            withTableBorder={false}
            stickyHeader
            miw={1100}
            style={{ tableLayout: "fixed" }}
          >
            <colgroup>
              <col style={{ width: 44 }} />
              <col style={{ width: 56 }} />
              <col style={{ width: 56 }} />
              <col style={{ width: 128 }} />
              <col style={{ width: 152 }} />
              <col style={{ width: 90 }} />
              <col style={{ width: 58 }} />
              <col style={{ width: 200 }} />
              <col style={{ width: 280 }} />
            </colgroup>
            <Table.Thead>
              <Table.Tr>
                <Table.Th w={44}>
                  <Checkbox
                    aria-label="Select all error samples on this page"
                    checked={allPageSelected}
                    indeterminate={somePageSelected}
                    onChange={(event) => setAllPageSelected(event.currentTarget.checked)}
                  />
                </Table.Th>
                <SortableTh label="Run" active={sort.key === "runId" ? sort.dir : undefined} onClick={() => toggleSort("runId")} />
                <SortableTh label="#" active={sort.key === "index" ? sort.dir : undefined} onClick={() => toggleSort("index")} />
                <SortableTh label="Benchmark" active={sort.key === "benchmark" ? sort.dir : undefined} onClick={() => toggleSort("benchmark")} />
                <SortableTh label="Model" active={sort.key === "model" ? sort.dir : undefined} onClick={() => toggleSort("model")} />
                <SortableTh label="Type" active={sort.key === "type" ? sort.dir : undefined} onClick={() => toggleSort("type")} />
                <Table.Th>Truth</Table.Th>
                <Table.Th>Prediction</Table.Th>
                <Table.Th>Message</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {paginatedShown.map((r) => (
                <Table.Tr
                  key={r.result_id}
                  bg={selectedResultIds.has(r.result_id) ? "var(--mantine-color-blue-light)" : undefined}
                >
                  <Table.Td>
                    <Checkbox
                      aria-label={`Select error sample ${r.result_id}`}
                      checked={selectedResultIds.has(r.result_id)}
                      onChange={(event) => setRowSelected(r.result_id, event.currentTarget.checked)}
                    />
                  </Table.Td>
                  <Table.Td>{r.run_id}</Table.Td>
                  <Table.Td>{r.index}</Table.Td>
                  <Table.Td>
                    <Group gap={5} wrap="nowrap">
                      <DimensionLabel value={r.benchmark} dimension="benchmark" />
                      <Text size="sm" c="dimmed">/</Text>
                      <DimensionLabel value={r.modulation} dimension="modulation" />
                      <SeedTag modulation={r.modulation} seed={r.seed} />
                    </Group>
                  </Table.Td>
                  <Table.Td>
                    <DimensionLabel value={r.model} dimension="model" />
                  </Table.Td>
                  <Table.Td>
                    <Badge
                      className="prism-error-type"
                      color="red"
                      variant="light"
                      title={errorTypeLabel(r.error_type ?? "unknown")}
                    >
                      {errorTypeLabel(r.error_type ?? "unknown")}
                    </Badge>
                  </Table.Td>
                  <Table.Td>{r.truth}</Table.Td>
                  <Table.Td
                    style={{
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      whiteSpace: "nowrap",
                    }}
                    title={r.prediction}
                  >
                    {r.prediction || "(empty)"}
                  </Table.Td>
                  <Table.Td
                    style={{
                      maxWidth: 320,
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      whiteSpace: "nowrap",
                    }}
                    title={[r.error_message, r.error_details].filter(Boolean).join(" ")}
                  >
                    {r.error_message ?? "n/a"}
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </ScrollArea>
        <TablePagination
          totalItems={sortedShown.length}
          page={currentPage}
          pageSize={pageSize}
          onPageChange={setPage}
          onPageSizeChange={(value) => {
            setPageSize(value);
            setPage(1);
          }}
        />
      </Card>
    </Stack>
  );
}
