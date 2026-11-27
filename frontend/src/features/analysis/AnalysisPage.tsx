import {
  Accordion,
  ActionIcon,
  Alert,
  Badge,
  Button,
  Card,
  Checkbox,
  Code,
  Container,
  Divider,
  Grid,
  Group,
  Loader,
  MultiSelect,
  Paper,
  ScrollArea,
  SegmentedControl,
  Select,
  Skeleton,
  Stack,
  Text,
  TextInput,
  Tooltip,
} from "@mantine/core";
import {
  IconAlertCircle,
  IconArrowDown,
  IconArrowUp,
  IconCheck,
  IconChevronLeft,
  IconChevronRight,
  IconColumns,
  IconHash,
  IconInfoCircle,
  IconNotes,
  IconPlayerPlay,
  IconRefresh,
  IconSearch,
  IconTarget,
  IconX,
  type Icon,
} from "@tabler/icons-react";
import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { notifications } from "@mantine/notifications";
import { useSearchParams } from "react-router-dom";
import { ClickablePaper } from "../../components/ClickablePaper";
import { DimensionLabel } from "../../components/DimensionLabel";
import { PageHeader } from "../../components/PageHeader";
import { SeedTag } from "../../components/SeedTag";
import { Metric } from "../../components/Stats";
import { API } from "../../lib/api";
import { formatThrownError } from "../../lib/errors";
import { runSamplesCache, runsCache } from "../../lib/evaluationCache";
import { patchJson, postJson } from "../../lib/http";
import { loadAllRunSamples, loadAllRuns } from "../../lib/loader";
import { rowSeed } from "../../lib/metrics";
import { variantLabel } from "../../lib/seeds";
import type {
  AnalysisRunSummary,
  ResultDetail,
  RunSubmissionResponse,
  SampleRow,
} from "../../lib/types";
import { MarkdownContent } from "../chat/components/MarkdownContent";
import { errorTypeLabel } from "../results/format";
import { posthocJudgeCandidates } from "../judging/judgeCandidates";
import { PosthocJudgeControl } from "../judging/PosthocJudgeControl";
import {
  type AnalysisMode,
  type AnalysisOrder,
  filterRows,
  findComparableRow,
  groupBySample,
  isIncorrectReviewCandidate,
  orderRows,
  type ReasoningScope,
  type ReviewState,
  reasoningOutlierThreshold,
  runSeed,
  type SampleGroup,
  seedOutcomeLabel,
  seedSiblingRuns,
  visibleGroups,
  withReview,
} from "./analysisRows";
import { prefetchResultDetails, useResultDetail } from "./useResultDetail";
import { judgeReasoningText, parseJudgeEvaluation } from "./judgeEvaluation";

const MODES: { label: string; value: AnalysisMode }[] = [
  { label: "Incorrect", value: "failures" },
  { label: "Errors", value: "errors" },
  { label: "Judge", value: "judge" },
  { label: "Outliers", value: "reasoning" },
  { label: "All", value: "all" },
];

const ORDERS: { label: string; value: AnalysisOrder }[] = [
  { label: "Default", value: "default" },
  { label: "Tokens", value: "tokens" },
  { label: "Random", value: "random" },
];

const REVIEW_STATES: { label: string; value: ReviewState }[] = [
  { label: "Unreviewed", value: "unreviewed" },
  { label: "Confirmed", value: "confirmed" },
  { label: "Corrected", value: "corrected" },
  { label: "All", value: "all" },
];

export function AnalysisPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const setSearchParamsRef = useRef(setSearchParams);
  setSearchParamsRef.current = setSearchParams;
  const [runs, setRuns] = useState<AnalysisRunSummary[]>([]);
  const [rows, setRows] = useState<SampleRow[]>([]);
  const [compareRows, setCompareRows] = useState<SampleRow[]>([]);
  const [thirdRows, setThirdRows] = useState<SampleRow[]>([]);
  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set());
  const [loadError, setLoadError] = useState<string | null>(null);
  const [rowsError, setRowsError] = useState<string | null>(null);
  const [compareError, setCompareError] = useState<string | null>(null);
  const [rerunError, setRerunError] = useState<string | null>(null);
  const [rerunMessage, setRerunMessage] = useState<string | null>(null);
  const [loadingRuns, setLoadingRuns] = useState(true);
  const [loadingRows, setLoadingRows] = useState(false);
  const [loadingCompareRows, setLoadingCompare] = useState(false);
  const [loadingThirdRows, setLoadingThird] = useState(false);
  const [rerunning, setRerunning] = useState(false);
  const [reviewing, setReviewing] = useState(false);
  const [reviewError, setReviewError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [reasoningScope, setReasoningScope] = useState<ReasoningScope>("either");
  const [runsCollapsed, setRunsCollapsed] = useState(false);
  const [samplesCollapsed, setSamplesCollapsed] = useState(false);

  const runId = numberParam(searchParams.get("run"));
  const compareRunId = numberParam(searchParams.get("compare"));
  const thirdRunId = numberParam(searchParams.get("compare2"));
  const resultId = numberParam(searchParams.get("result"));
  const mode = enumParam<AnalysisMode>(
    searchParams.get("mode"),
    ["failures", "errors", "judge", "reasoning", "all"],
    "all"
  );
  const order = enumParam<AnalysisOrder>(
    searchParams.get("order"),
    ["default", "tokens", "random"],
    "default"
  );
  const reviewState = enumParam<ReviewState>(
    searchParams.get("review"),
    ["unreviewed", "confirmed", "corrected", "all"],
    "unreviewed"
  );
  const seed = numberParam(searchParams.get("seed")) ?? 1;
  const runIdRef = useRef(runId);
  const resultIdRef = useRef(resultId);
  runIdRef.current = runId;
  resultIdRef.current = resultId;

  const activeRun = runs.find((run) => run.run_id === runId) ?? null;
  const compareRun = runs.find((run) => run.run_id === compareRunId) ?? null;
  const thirdRun = runs.find((run) => run.run_id === thirdRunId) ?? null;

  // The runs of the other modulation seeds of the active run's variant. With more than
  // one seed, samples are shown aggregated over all seeds unless a single seed is chosen.
  const siblingRuns = useMemo(
    () => (activeRun ? seedSiblingRuns(activeRun, runs) : []),
    [activeRun, runs]
  );
  const siblingKey = (
    siblingRuns.length ? siblingRuns.map((run) => run.run_id) : runId ? [runId] : []
  ).join(",");
  const seedView: "all" | "single" =
    siblingRuns.length > 1 && searchParams.get("seedview") !== "single" ? "all" : "single";

  const updateParams = useCallback((patch: Record<string, string | number | null>) => {
    setSearchParamsRef.current((current) => {
      const next = new URLSearchParams(current);
      for (const [key, value] of Object.entries(patch)) {
        if (value == null || value === "") next.delete(key);
        else next.set(key, String(value));
      }
      return next;
    }, { replace: true });
  }, []);

  // Reload whenever the caches are invalidated (refresh button, finished jobs, reviews).
  const runsRevision = useSyncExternalStore(runsCache.subscribe, runsCache.getRevision);
  const samplesRevision = useSyncExternalStore(runSamplesCache.subscribe, runSamplesCache.getRevision);

  useEffect(() => {
    let active = true;
    setLoadingRuns(true);
    loadAllRuns()
      .then((data) => {
        if (!active) return;
        setRuns(data);
        setLoadError(null);
        if (!runIdRef.current && data[0]) updateParams({ run: data[0].run_id });
      })
      .catch((error) => {
        if (active) setLoadError(formatThrownError(error));
      })
      .finally(() => {
        if (active) setLoadingRuns(false);
      });
    return () => { active = false; };
  }, [updateParams, runsRevision]);

  useEffect(() => {
    const runIds = siblingKey ? siblingKey.split(",").map(Number) : [];
    if (!runIds.length) {
      setRows([]);
      setRowsError(null);
      return;
    }
    let active = true;
    setLoadingRows(true);
    setSelectedIds(new Set());
    Promise.all(runIds.map(loadAllRunSamples))
      .then((loaded) => {
        if (!active) return;
        const data = loaded.flat();
        setRows(data);
        setRowsError(null);
        const selectedExists = resultIdRef.current != null &&
          data.some((row) => row.result_id === resultIdRef.current);
        if (!selectedExists) {
          const first = data.find((row) => row.run_id === runIdRef.current) ?? data[0];
          updateParams({ result: first?.result_id ?? null });
        }
      })
      .catch((error) => {
        if (active) {
          setRows([]);
          setRowsError(formatThrownError(error));
        }
      })
      .finally(() => {
        if (active) setLoadingRows(false);
      });
    return () => { active = false; };
  }, [siblingKey, updateParams, samplesRevision]);

  const { detail, loading: loadingDetail, error: detailError } = useResultDetail(resultId);

  useEffect(() => {
    if (!compareRunId) {
      setCompareRows([]);
      return;
    }
    let active = true;
    setLoadingCompare(true);
    loadAllRunSamples(compareRunId)
      .then((data) => {
        if (!active) return;
        setCompareRows(data);
        setCompareError(null);
      })
      .catch((error) => {
        if (active) setCompareError(formatThrownError(error));
      })
      .finally(() => {
        if (active) setLoadingCompare(false);
      });
    return () => { active = false; };
  }, [compareRunId, samplesRevision]);

  useEffect(() => {
    if (!thirdRunId) {
      setThirdRows([]);
      return;
    }
    let active = true;
    setLoadingThird(true);
    loadAllRunSamples(thirdRunId)
      .then((data) => {
        if (!active) return;
        setThirdRows(data);
        setCompareError(null);
      })
      .catch((error) => {
        if (active) setCompareError(formatThrownError(error));
      })
      .finally(() => {
        if (active) setLoadingThird(false);
      });
    return () => { active = false; };
  }, [thirdRunId, samplesRevision]);

  const activeRows = useMemo(() => rows.filter((row) => row.run_id === runId), [rows, runId]);
  const scopeRows = seedView === "all" ? rows : activeRows;
  const visibleRows = useMemo(
    () => orderRows(
      filterRows(scopeRows, mode, query, reasoningScope, reviewState),
      order,
      seed,
      reasoningScope
    ),
    [mode, order, query, reasoningScope, reviewState, scopeRows, seed]
  );
  // The sample list: one entry per sample over all seeds, or one per row of a single seed.
  const listItems = useMemo<SampleGroup[]>(
    () =>
      seedView === "all"
        ? visibleGroups(groupBySample(rows), visibleRows, order, seed, reasoningScope)
        : visibleRows.map((row) => ({
            key: String(row.result_id),
            sampleIndex: row.sample_index ?? row.index,
            rows: [row],
          })),
    [order, reasoningScope, rows, seed, seedView, visibleRows]
  );

  const reviewCandidates = scopeRows.filter(isIncorrectReviewCandidate);
  const reviewCompleted = reviewCandidates.filter(
    (row) => row.human_correct != null
  ).length;

  const selectedRow = rows.find((row) => row.result_id === resultId) ?? null;
  const selectedSeed = selectedRow ? rowSeed(selectedRow) : null;

  /** Select a result and show the run (seed) it belongs to. */
  const selectRow = useCallback((row: SampleRow | null | undefined) => {
    updateParams(row ? { result: row.result_id, run: row.run_id } : { result: null });
  }, [updateParams]);

  /** The row of a list entry to show, keeping the currently shown seed where possible. */
  const representative = useCallback(
    (item: SampleGroup | undefined) =>
      item?.rows.find((row) => rowSeed(row) === selectedSeed) ?? item?.rows[0],
    [selectedSeed]
  );

  useEffect(() => {
    if (loadingRows) return;
    if (!listItems.some((item) => item.rows.some((row) => row.result_id === resultId))) {
      selectRow(representative(listItems[0]));
    }
  }, [listItems, loadingRows, representative, resultId, selectRow]);

  const selectedIndex = listItems.findIndex((item) =>
    item.rows.some((row) => row.result_id === resultId)
  );
  const seedChoices = selectedRow
    ? rows
        .filter((row) => (row.sample_index ?? row.index) === (selectedRow.sample_index ?? selectedRow.index))
        .sort((a, b) => rowSeed(a) - rowSeed(b))
    : [];
  const comparableRow = findComparableRow(
    selectedRow,
    compareRows,
    activeRun?.benchmark === compareRun?.benchmark
  );
  const thirdComparableRow = findComparableRow(
    selectedRow,
    thirdRows,
    activeRun?.benchmark === thirdRun?.benchmark
  );
  const selectedErrorRows = listItems.flatMap((item) =>
    item.rows.filter((row) => row.error_type && selectedIds.has(row.result_id))
  );

  const { detail: compareDetail, loading: loadingCompareDetail, error: compareDetailError } =
    useResultDetail(compareRunId ? comparableRow?.result_id ?? null : null);
  const { detail: thirdDetail, loading: loadingThirdDetail, error: thirdDetailError } =
    useResultDetail(thirdRunId ? thirdComparableRow?.result_id ?? null : null);
  const loadingCompare = loadingCompareRows || loadingCompareDetail;
  const loadingThird = loadingThirdRows || loadingThirdDetail;

  useEffect(() => {
    if (loadingRows || selectedIndex < 0 || !detail || detail.result_id !== resultId) return;
    const neighbours = [1, 2, 3, 4, 5, -1, -2]
      .map((offset) => representative(listItems[selectedIndex + offset]))
      .filter((row): row is SampleRow => row != null);
    const ids = neighbours.flatMap((row) => {
      const compare = compareRunId ? findComparableRow(row, compareRows, activeRun?.benchmark === compareRun?.benchmark) : null;
      const third = thirdRunId ? findComparableRow(row, thirdRows, activeRun?.benchmark === thirdRun?.benchmark) : null;
      return [row.result_id, compare?.result_id, third?.result_id]
        .filter((id): id is number => id != null);
    });
    return prefetchResultDetails(ids);
  }, [loadingRows, selectedIndex, listItems, representative, detail, resultId, compareRunId, thirdRunId, compareRows, thirdRows, activeRun?.benchmark, compareRun?.benchmark, thirdRun?.benchmark]);

  const moveSelection = useCallback((direction: 1 | -1) => {
    if (listItems.length === 0) return;
    const current = selectedIndex >= 0 ? selectedIndex : 0;
    const next = Math.min(Math.max(current + direction, 0), listItems.length - 1);
    selectRow(representative(listItems[next]));
  }, [listItems, representative, selectRow, selectedIndex]);

  const refreshActiveRun = useCallback(async () => {
    if (!runId) return;
    const [nextRows, nextRuns] = await Promise.all([
      Promise.all(siblingKey.split(",").map(Number).map(loadAllRunSamples)),
      loadAllRuns(),
    ]);
    setRows(nextRows.flat());
    setRuns(nextRuns);
  }, [runId, siblingKey]);

  const reviewSelected = useCallback(async (verdict: boolean | null) => {
    if (!resultId || !detail || reviewing) return;
    const nextRow = selectedIndex >= 0
      ? representative(listItems[selectedIndex + 1]) ??
        representative(listItems[selectedIndex - 1]) ?? null
      : null;
    const reviewedRunId = rows.find((row) => row.result_id === resultId)?.run_id ?? runId;
    setReviewing(true);
    setReviewError(null);
    try {
      const updated = await patchJson<ResultDetail>(
        API.resultReview(resultId),
        { verdict },
        "Human review could not be saved"
      );
      // Patch the cached run in place; the review only invalidates the run list.
      const applyReview = (current: SampleRow[]) => withReview(current, updated);
      setRows(applyReview);
      if (reviewedRunId) runSamplesCache.update(reviewedRunId, applyReview);
      if (mode === "failures" && reviewState === "unreviewed" && verdict != null) {
        selectRow(nextRow);
      }
      notifications.show({
        color: "teal",
        title: "Review saved",
        message:
          verdict === null
            ? "Review cleared."
            : `Sample marked ${verdict ? "correct" : "incorrect"}.`,
      });
    } catch (error) {
      setReviewError(formatThrownError(error));
    } finally {
      setReviewing(false);
    }
  }, [detail, listItems, mode, representative, resultId, reviewState, reviewing, rows, runId, selectRow, selectedIndex]);

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      const target = event.target as HTMLElement | null;
      if (
        target?.isContentEditable ||
        target?.closest("input, textarea, select, [contenteditable='true'], [role='textbox']")
      ) {
        return;
      }
      if (event.key === "j" || event.key === "ArrowDown") {
        event.preventDefault();
        moveSelection(1);
      }
      if (event.key === "k" || event.key === "ArrowUp") {
        event.preventDefault();
        moveSelection(-1);
      }
      if (event.key === "r" && order === "random") {
        event.preventDefault();
        updateParams({ seed: Date.now() % 100000 });
      }
      if (mode === "failures" && detail && !reviewing && event.key.toLowerCase() === "c") {
        event.preventDefault();
        void reviewSelected(true);
      }
      if (mode === "failures" && detail && !reviewing && event.key.toLowerCase() === "x") {
        event.preventDefault();
        void reviewSelected(false);
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [detail, mode, moveSelection, order, reviewSelected, reviewing, updateParams]);

  function selectRun(nextRunId: number) {
    updateParams({
      run: nextRunId,
      result: null,
      compare: nextRunId === compareRunId ? null : compareRunId,
      compare2: nextRunId === thirdRunId ? null : thirdRunId,
    });
  }

  function toggleItem(item: SampleGroup) {
    const errorIds = item.rows.filter((row) => row.error_type).map((row) => row.result_id);
    if (!errorIds.length) return;
    setSelectedIds((current) => {
      const next = new Set(current);
      const selected = errorIds.every((id) => next.has(id));
      for (const id of errorIds) {
        if (selected) next.delete(id);
        else next.add(id);
      }
      return next;
    });
  }

  function selectSeedView(value: string | null) {
    if (value === "all") {
      updateParams({ seedview: null });
      return;
    }
    const nextRunId = Number(value);
    const sampleIndex = selectedRow ? selectedRow.sample_index ?? selectedRow.index : null;
    const match = rows.find(
      (row) => row.run_id === nextRunId && (row.sample_index ?? row.index) === sampleIndex
    );
    updateParams({ seedview: "single", run: nextRunId, result: match?.result_id ?? null });
  }

  async function rerunSelectedErrors() {
    if (selectedErrorRows.length === 0) return;
    setRerunning(true);
    setRerunError(null);
    setRerunMessage(null);
    try {
      const response = await postJson<RunSubmissionResponse>(
        API.rerunErrors,
        { result_ids: selectedErrorRows.map((row) => row.result_id), provider: null },
        "Selected errors could not be rerun"
      );
      setSelectedIds(new Set());
      setRerunMessage(`Queued rerun job ${response.job_id.slice(0, 8)}.`);
    } catch (error) {
      setRerunError(formatThrownError(error));
    } finally {
      setRerunning(false);
    }
  }

  return (
    <Container fluid px={{ base: "md", lg: "lg" }} py={{ base: "md", lg: "lg" }} className="prism-analysis-page">
      <Stack gap="md">
        <Group justify="space-between" align="flex-end" wrap="wrap">
          <PageHeader
            title="Analysis"
            subtitle="Inspect individual samples, compare runs, and human-review model judgments."
          />
          <Group gap={4}>
            <Tooltip label="Previous sample (K or Up)">
              <ActionIcon variant="default" size="sm" onClick={() => moveSelection(-1)} disabled={!listItems.length}>
                <IconArrowUp size={15} />
              </ActionIcon>
            </Tooltip>
            <span className="prism-kbd-badge">K</span>
            <Tooltip label="Next sample (J or Down)">
              <ActionIcon variant="default" size="sm" onClick={() => moveSelection(1)} disabled={!listItems.length}>
                <IconArrowDown size={15} />
              </ActionIcon>
            </Tooltip>
            <span className="prism-kbd-badge">J</span>
          </Group>
        </Group>

        {[loadError, rowsError, detailError, compareError, compareDetailError, thirdDetailError, rerunError, reviewError].filter(Boolean).map((error) => (
          <Alert key={error} color="red">{error}</Alert>
        ))}
        {rerunMessage && <Alert color="teal">{rerunMessage}</Alert>}

        <Grid gutter="sm">
          <Grid.Col span={{ base: 12, lg: runsCollapsed ? 0.7 : 2.5 }}>
            {runsCollapsed ? (
              <CollapsedRail label="Runs" onExpand={() => setRunsCollapsed(false)} />
            ) : (
              <RunPicker
                runs={runs}
                activeRunId={runId}
                loading={loadingRuns}
                onSelect={selectRun}
                onCollapse={() => setRunsCollapsed(true)}
              />
            )}
          </Grid.Col>
          <Grid.Col span={{ base: 12, lg: runsCollapsed ? 11.3 : 9.5 }}>
            <Stack gap="sm">
              {activeRun && (
                <RunSummary
                  run={activeRun}
                  seedCount={siblingRuns.length}
                  rows={activeRows}
                  visibleRows={visibleRows.filter((row) => row.run_id === runId)}
                  selectedResultId={resultId}
                  runs={runs}
                  compareRunIds={[compareRunId, thirdRunId].filter((id): id is number => id != null)}
                  onCompare={(values) => updateParams({ compare: values[0] ?? null, compare2: values[1] ?? null })}
                  onJudgingCompleted={refreshActiveRun}
                />
              )}
              <Grid gutter="sm">
                <Grid.Col span={{ base: 12, md: samplesCollapsed ? 1 : compareRun || thirdRun ? 3 : 5 }}>
                  {samplesCollapsed ? (
                    <CollapsedRail label="Samples" onExpand={() => setSamplesCollapsed(false)} />
                  ) : (
                    <Card p="md" className="prism-analysis-samples">
                      <Stack gap="sm">
                        <Group justify="space-between">
                          <Group gap={6}>
                            <Text fw={700} size="sm">Samples</Text>
                            <Text size="xs" c="dimmed">({listItems.length})</Text>
                            {loadingRows && <Loader size="xs" color="gray" />}
                          </Group>
                          <Tooltip label="Collapse samples">
                            <ActionIcon size="sm" variant="subtle" onClick={() => setSamplesCollapsed(true)}>
                              <IconChevronLeft size={16} />
                            </ActionIcon>
                          </Tooltip>
                        </Group>
                        {siblingRuns.length > 1 && (
                          <Select
                            size="xs"
                            aria-label="Seeds"
                            data={[
                              { value: "all", label: `All ${siblingRuns.length} seeds` },
                              ...siblingRuns.map((run) => ({
                                value: String(run.run_id),
                                label: `Seed ${runSeed(run)} · run #${run.run_id}`,
                              })),
                            ]}
                            value={seedView === "all" ? "all" : String(runId)}
                            onChange={selectSeedView}
                            allowDeselect={false}
                          />
                        )}
                        {compareRun || thirdRun ? (
                          <Select size="xs" label="Sample view" data={MODES} value={mode} onChange={(value) => updateParams({ mode: value, result: null })} allowDeselect={false} />
                        ) : (
                          <SegmentedControl size="xs" fullWidth data={MODES} value={mode} onChange={(value) => updateParams({ mode: value, result: null })} />
                        )}
                        <Group gap="xs" grow>
                          <SegmentedControl
                            size="xs"
                            data={ORDERS}
                            value={order}
                            onChange={(value) => updateParams({ order: value, seed: value === "random" ? seed : null })}
                          />
                          {order === "random" && (
                            <Tooltip label={`Seed ${seed}`}>
                              <ActionIcon variant="default" onClick={() => updateParams({ seed: Date.now() % 100000 })}>
                                <IconRefresh size={16} />
                              </ActionIcon>
                            </Tooltip>
                          )}
                        </Group>
                        {mode === "reasoning" && (
                          <Stack gap={6}>
                            <Group gap={6} wrap="nowrap">
                              <IconInfoCircle size={14} color="var(--mantine-color-dimmed)" />
                              <Text size="xs" c="dimmed">
                                Highest 10% by reasoning tokens
                                {reasoningOutlierThreshold(scopeRows, reasoningScope) != null
                                  ? ` (at least ${reasoningOutlierThreshold(scopeRows, reasoningScope)} tokens)`
                                  : ""}
                              </Text>
                            </Group>
                            <SegmentedControl
                              size="xs"
                              data={[{ label: "Either", value: "either" }, { label: "Model", value: "model" }, { label: "Judge", value: "judge" }]}
                              value={reasoningScope}
                              onChange={(value) => setReasoningScope(value as ReasoningScope)}
                            />
                          </Stack>
                        )}
                        {mode === "failures" && (
                          <Stack gap={6}>
                            <SegmentedControl
                              size="xs"
                              fullWidth
                              data={REVIEW_STATES}
                              value={reviewState}
                              onChange={(value) => updateParams({ review: value, result: null })}
                            />
                            <Group justify="space-between" gap="xs">
                              <Text size="xs" c="dimmed">
                                Human-reviewed {reviewCompleted} of {reviewCandidates.length}
                              </Text>
                              <Text size="xs" c="dimmed">C correct · X incorrect</Text>
                            </Group>
                          </Stack>
                        )}
                        <TextInput
                          size="xs"
                          aria-label="Search samples"
                          leftSection={<IconSearch size={15} />}
                          placeholder="Search samples…"
                          value={query}
                          onChange={(event) => setQuery(event.currentTarget.value)}
                        />
                        {selectedErrorRows.length > 0 && (
                          <Group justify="space-between">
                            <Text size="sm" c="dimmed">{selectedErrorRows.length} error rows selected</Text>
                            <Button size="xs" leftSection={<IconPlayerPlay size={14} />} loading={rerunning} onClick={() => void rerunSelectedErrors()}>
                              Rerun
                            </Button>
                          </Group>
                        )}
                        <SampleList
                          items={listItems}
                          aggregated={seedView === "all"}
                          selectedResultId={resultId}
                          selectedIds={selectedIds}
                          showErrorSelection={mode === "errors"}
                          onToggle={toggleItem}
                          onSelect={(item) => selectRow(representative(item))}
                        />
                      </Stack>
                    </Card>
                  )}
                </Grid.Col>
                <Grid.Col span={{ base: 12, md: samplesCollapsed ? 11 : compareRun || thirdRun ? 9 : 7 }}>
                  {compareRun || thirdRun ? (
                    <Grid gutter="sm">
                      <Grid.Col span={{ base: 12, lg: thirdRun ? 4 : 6 }}>
                        <ResultDetailPane
                          detail={detail}
                          loading={loadingDetail}
                          compact
                          label={`Run #${activeRun?.run_id ?? ""}`}
                          reviewing={reviewing}
                          onReview={(verdict) => void reviewSelected(verdict)}
                          seedChoices={seedChoices}
                          onSeedSelect={selectRow}
                        />
                      </Grid.Col>
                      {compareRun && (
                        <Grid.Col span={{ base: 12, lg: thirdRun ? 4 : 6 }}>
                          {selectedRow && !loadingCompare && !comparableRow ? (
                            <MissingComparison runId={compareRun.run_id} />
                          ) : (
                            <ResultDetailPane detail={compareDetail} loading={loadingCompare} compact label={`Run #${compareRun.run_id}`} />
                          )}
                        </Grid.Col>
                      )}
                      {thirdRun && (
                        <Grid.Col span={{ base: 12, lg: 4 }}>
                          {selectedRow && !loadingThird && !thirdComparableRow ? (
                            <MissingComparison runId={thirdRun.run_id} />
                          ) : (
                            <ResultDetailPane detail={thirdDetail} loading={loadingThird} compact label={`Run #${thirdRun.run_id}`} />
                          )}
                        </Grid.Col>
                      )}
                    </Grid>
                  ) : (
                    <ResultDetailPane
                      detail={detail}
                      loading={loadingDetail}
                      reviewing={reviewing}
                      onReview={(verdict) => void reviewSelected(verdict)}
                      seedChoices={seedChoices}
                      onSeedSelect={selectRow}
                    />
                  )}
                </Grid.Col>
              </Grid>
            </Stack>
          </Grid.Col>
        </Grid>
      </Stack>
    </Container>
  );
}

function RunPicker({ runs, activeRunId, loading, onSelect, onCollapse }: {
  runs: AnalysisRunSummary[];
  activeRunId: number | null;
  loading: boolean;
  onSelect: (runId: number) => void;
  onCollapse: () => void;
}) {
  const [browseBy, setBrowseBy] = useState<"model" | "benchmark">("model");
  const [query, setQuery] = useState("");
  const normalized = query.trim().toLowerCase();
  const groups = groupRuns(runs.filter((run) =>
    [run.model, run.benchmark, run.modulation, String(run.run_id)].some((value) => value.toLowerCase().includes(normalized))
  ), browseBy);

  return (
    <Card p="md" className="prism-analysis-runs">
      <Stack gap="sm">
        <Group justify="space-between">
          <Text fw={700}>Runs</Text>
          <Group gap={6}>
            {loading && <Loader size="xs" color="gray" />}
            <Tooltip label="Collapse runs">
              <ActionIcon size="sm" variant="subtle" onClick={onCollapse}><IconChevronLeft size={16} /></ActionIcon>
            </Tooltip>
          </Group>
        </Group>
        <SegmentedControl
          size="xs"
          fullWidth
          value={browseBy}
          onChange={(value) => setBrowseBy(value as typeof browseBy)}
          data={[{ label: "By model", value: "model" }, { label: "By benchmark", value: "benchmark" }]}
        />
        <TextInput size="xs" leftSection={<IconSearch size={14} />} placeholder="Find a run…" value={query} onChange={(event) => setQuery(event.currentTarget.value)} />
        <ScrollArea h={{ base: 420, lg: "calc(100dvh - 285px)" }} mih={300}>
          <Accordion multiple defaultValue={groups.slice(0, 4).map(([name]) => name)} variant="separated" className="prism-analysis-run-groups">
            {groups.map(([name, group]) => (
              <Accordion.Item key={name} value={name}>
                <Accordion.Control>
                  <Group justify="space-between" wrap="nowrap">
                    <Text size="sm" fw={600} lineClamp={1}>{name}</Text>
                    <Text size="xs" c="dimmed" fw={600}>{group.length}</Text>
                  </Group>
                </Accordion.Control>
                <Accordion.Panel>
                  <Stack gap={6}>
                    {group.map((run) => (
                      <ClickablePaper
                        key={run.run_id}
                        p={8}
                        withBorder
                        className="prism-analysis-run"
                        selected={run.run_id === activeRunId}
                        data-active={run.run_id === activeRunId || undefined}
                        onClick={() => onSelect(run.run_id)}
                        aria-label={`Run #${run.run_id} · ${run.model} · ${variantLabel(run.benchmark, run.modulation, run.seed)}`}
                      >
                        <Stack gap={3}>
                          <Group gap="xs" wrap="nowrap">
                            <AnalysisMeta icon={IconHash} value={`${run.run_id}`} />
                            <Text size="xs" lineClamp={1}>{browseBy === "model" ? run.benchmark : run.model}</Text>
                          </Group>
                          <Text size="xs" c="dimmed" lineClamp={1}>
                            {run.modulation} <SeedTag modulation={run.modulation} seed={run.seed} />
                          </Text>
                          <Group gap={6}>
                            <AnalysisMeta icon={IconTarget} value={formatPercent(run.accuracy)} />
                            {run.error_count > 0 && <AnalysisMeta icon={IconAlertCircle} value={`${run.error_count} errors`} color="red" />}
                          </Group>
                        </Stack>
                      </ClickablePaper>
                    ))}
                  </Stack>
                </Accordion.Panel>
              </Accordion.Item>
            ))}
          </Accordion>
          {!loading && !groups.length && <Text size="sm" c="dimmed" ta="center" py="md">No runs match.</Text>}
        </ScrollArea>
      </Stack>
    </Card>
  );
}

function RunSummary({
  run,
  seedCount,
  rows,
  visibleRows,
  selectedResultId,
  runs,
  compareRunIds,
  onCompare,
  onJudgingCompleted,
}: {
  run: AnalysisRunSummary;
  /** Number of modulation seeds stored for the run's variant. */
  seedCount: number;
  rows: SampleRow[];
  visibleRows: SampleRow[];
  selectedResultId: number | null;
  runs: AnalysisRunSummary[];
  compareRunIds: number[];
  onCompare: (runIds: number[]) => void;
  onJudgingCompleted: () => Promise<void>;
}) {
  const tokenRows = rows.filter((row) => row.total_tokens != null);
  const avgTokens = tokenRows.length
    ? tokenRows.reduce((sum, row) => sum + (row.total_tokens ?? 0), 0) / tokenRows.length
    : null;
  const options = runs
    .filter((candidate) => candidate.run_id !== run.run_id)
    .sort((a, b) => Number(b.model === run.model) - Number(a.model === run.model) || b.run_id - a.run_id)
    .map((candidate) => ({
      value: String(candidate.run_id),
      label: `#${candidate.run_id} · ${candidate.model} · ${variantLabel(candidate.benchmark, candidate.modulation, candidate.seed)}`,
    }));

  return (
    <Paper p="sm" withBorder className="prism-analysis-summary">
      <div className="prism-analysis-summary-grid">
        <Group gap="xs" align="center">
          <AnalysisMeta icon={IconHash} value={`${run.run_id}`} />
          <DimensionLabel value={run.model} dimension="model" />
          <Text size="sm" c="dimmed">·</Text>
          <DimensionLabel value={run.benchmark} dimension="benchmark" />
          <Text size="sm" c="dimmed">·</Text>
          <DimensionLabel value={run.modulation} dimension="modulation" />
          <SeedTag modulation={run.modulation} seed={run.seed} />
          {seedCount > 1 && <Text size="sm" c="dimmed">({seedCount} seeds)</Text>}
        </Group>
        <Group gap="md" justify="space-between" className="prism-analysis-metrics" wrap="nowrap">
          <Metric label="Accuracy" value={formatPercent(run.accuracy)} />
          <Metric label="Incorrect" value={run.incorrect_count} />
          <Metric label="Errors" value={run.error_count} />
          <Metric label="Avg Tokens" value={formatNumber(avgTokens)} />
          <Metric label="Avg Reasoning" value={formatNumber(run.avg_reasoning_tokens)} />
        </Group>
        <Divider className="prism-analysis-summary-divider" />
        <Stack gap="xs" className="prism-analysis-compare">
          <MultiSelect
            size="xs"
            label="Compare with runs"
            clearable
            searchable
            hidePickedOptions
            maxValues={2}
            leftSection={<IconColumns size={15} />}
            placeholder="Select up to 2 runs to compare side-by-side"
            value={compareRunIds.map(String)}
            data={options}
            onChange={(values) => onCompare(values.map(Number))}
          />
          <RunJudgeControl
            run={run}
            rows={rows}
            visibleRows={visibleRows}
            selectedResultId={selectedResultId}
            onCompleted={onJudgingCompleted}
          />
        </Stack>
      </div>
    </Paper>
  );
}

function RunJudgeControl({
  run,
  rows,
  visibleRows,
  selectedResultId,
  onCompleted,
}: {
  run: AnalysisRunSummary;
  rows: SampleRow[];
  visibleRows: SampleRow[];
  selectedResultId: number | null;
  onCompleted: () => Promise<void>;
}) {
  const allCandidates = posthocJudgeCandidates(rows);
  const eligibleIds = new Set(allCandidates.map((row) => row.result_id));
  const visibleCandidateIds = visibleRows
    .filter((row) => eligibleIds.has(row.result_id))
    .map((row) => row.result_id);
  const singleCandidateIds =
    selectedResultId != null && eligibleIds.has(selectedResultId)
      ? [selectedResultId]
      : [];
  const formatCandidates = allCandidates.filter(
    (row) => row.error_type === "answer_format"
  );

  return (
    <Group gap="xs" wrap="wrap">
      <PosthocJudgeControl
        runId={run.run_id}
        title={`Judge deterministic failures · Run #${run.run_id}`}
        quickScope={{ value: "single", label: "Judge sample" }}
        scopes={[
          {
            value: "all_failures",
            label: "All unjudged failures",
            apiScope: "all_failures",
            count: allCandidates.length,
          },
          {
            value: "format_errors",
            label: "Answer-format failures",
            apiScope: "format_errors",
            count: formatCandidates.length,
          },
          {
            value: "current_view",
            label: "Current filtered view",
            apiScope: "selected",
            count: visibleCandidateIds.length,
            resultIds: visibleCandidateIds,
          },
          {
            value: "single",
            label: "Current sample",
            apiScope: "selected",
            count: singleCandidateIds.length,
            resultIds: singleCandidateIds,
          },
        ]}
        onCompleted={onCompleted}
      />
    </Group>
  );
}

function SampleList({ items, aggregated, selectedResultId, selectedIds, showErrorSelection, onToggle, onSelect }: {
  /** One entry per sample; aggregated entries hold one row per seed. */
  items: SampleGroup[];
  aggregated: boolean;
  selectedResultId: number | null;
  selectedIds: Set<number>;
  showErrorSelection: boolean;
  onToggle: (item: SampleGroup) => void;
  onSelect: (item: SampleGroup) => void;
}) {
  if (!items.length) return <Paper p="md" withBorder><Text size="sm" c="dimmed" ta="center">No samples match this view.</Text></Paper>;
  return (
    <ScrollArea h={{ base: 360, lg: "calc(100dvh - 436px)" }} mih={260}>
      <Stack gap={6}>
        {items.map((item) => {
          const active = item.rows.some((row) => row.result_id === selectedResultId);
          const errorRows = item.rows.filter((row) => row.error_type);
          const shown = item.rows.find((row) => row.result_id === selectedResultId) ?? item.rows[0];
          return (
            <ClickablePaper
              key={item.key}
              p={10}
              withBorder
              className="prism-analysis-sample"
              data-active={active || undefined}
              selected={active}
              onClick={() => onSelect(item)}
              aria-label={`Sample ${item.sampleIndex}: ${outcomeSummary(item)}`}
            >
              <Group align="flex-start" wrap="nowrap" gap="xs">
                {showErrorSelection && (
                  <Checkbox
                    size="xs"
                    checked={errorRows.length > 0 && errorRows.every((row) => selectedIds.has(row.result_id))}
                    disabled={!errorRows.length}
                    onClick={(event) => event.stopPropagation()}
                    onChange={() => onToggle(item)}
                    aria-label="Select errored row"
                    mt={2}
                  />
                )}
                <Stack gap={4} style={{ flex: 1, minWidth: 0 }}>
                  <Group justify="space-between" wrap="nowrap">
                    <Group gap={6} wrap="nowrap">
                      <AnalysisMeta icon={IconHash} value={`${item.sampleIndex}`} />
                      {aggregated ? (
                        <SeedOutcomes item={item} />
                      ) : (
                        <>
                          <AnalysisMeta icon={shown.correct ? IconCheck : IconX} value={shown.correct ? "Correct" : "Incorrect"} color={shown.correct ? "teal" : "red"} />
                          {shown.error_type && <AnalysisMeta icon={IconAlertCircle} value={errorTypeLabel(shown.error_type)} color="red" />}
                        </>
                      )}
                    </Group>
                    {!aggregated && shown.reasoning_tokens != null && <TokenBadge label="R" value={shown.reasoning_tokens} />}
                  </Group>
                  <Text size="sm" fw={500} lh={1.35} lineClamp={2}>{shown.question}</Text>
                  <Text size="xs" c="dimmed" lineClamp={1}>
                    {aggregated
                      ? item.rows.map(seedOutcomeLabel).join(" · ")
                      : shown.error_message || shown.prediction || "No prediction stored"}
                  </Text>
                </Stack>
              </Group>
            </ClickablePaper>
          );
        })}
      </Stack>
    </ScrollArea>
  );
}

/** Correct and error counts of a sample over its seeds, e.g. "1/5 correct · 3 errors". */
function SeedOutcomes({ item }: { item: SampleGroup }) {
  const correct = item.rows.filter((row) => row.correct).length;
  const errors = item.rows.filter((row) => row.error_type).length;
  const total = item.rows.length;
  return (
    <>
      <AnalysisMeta
        icon={correct === total ? IconCheck : IconX}
        value={`${correct}/${total} correct`}
        color={correct === total ? "teal" : correct === 0 ? "red" : undefined}
      />
      {errors > 0 && (
        <AnalysisMeta icon={IconAlertCircle} value={`${errors} error${errors === 1 ? "" : "s"}`} color="red" />
      )}
    </>
  );
}

function outcomeSummary(item: SampleGroup): string {
  const correct = item.rows.filter((row) => row.correct).length;
  return item.rows.length === 1
    ? item.rows[0].correct ? "correct" : "incorrect"
    : `${correct} of ${item.rows.length} seeds correct`;
}

function ResultDetailPane({
  detail,
  loading,
  compact = false,
  label,
  reviewing = false,
  onReview,
  seedChoices = [],
  onSeedSelect,
}: {
  detail: ResultDetail | null;
  loading: boolean;
  compact?: boolean;
  label?: string;
  reviewing?: boolean;
  onReview?: (verdict: boolean | null) => void;
  /** The results of the shown sample for every seed of the variant. */
  seedChoices?: SampleRow[];
  onSeedSelect?: (row: SampleRow) => void;
}) {
  if (loading) return (
    <Card h={{ base: "auto", lg: "calc(100dvh - 236px)" }} mih={{ base: 380, lg: 520 }}>
      <Stack gap="md"><Skeleton height={28} width="45%" /><Skeleton height={72} /><Skeleton height={160} /><Skeleton height={160} /></Stack>
    </Card>
  );
  if (!detail) return <Card h={{ base: "auto", lg: "calc(100dvh - 236px)" }} mih={{ base: 380, lg: 520 }}><Group justify="center" h="100%" mih={240}><Text c="dimmed">Select a sample to inspect.</Text></Group></Card>;
  const judge = parseJudgeEvaluation(detail.judge_evaluation);
  const verdict = judge.kind === "parsed" && typeof judge.value.correct === "boolean" ? judge.value.correct : null;
  const reasoning = judge.kind === "parsed" ? judgeReasoningText(judge.value.reasoning) : null;

  return (
    <Card key={detail.result_id} p="md" className="prism-analysis-detail prism-analysis-sample-enter">
      <ScrollArea h={{ base: 380, lg: "calc(100dvh - 268px)" }} mih={{ base: 320, lg: 488 }}>
        <Stack gap="sm">
          <Stack gap={4}>
            <Group gap="xs" wrap="wrap">
              {label && <AnalysisMeta icon={IconNotes} value={label} />}
              <AnalysisMeta icon={IconHash} value={`Sample ${detail.sample_index ?? "unknown"}`} />
              <AnalysisMeta icon={detail.correct ? IconCheck : IconX} value={detail.correct ? "Correct" : "Incorrect"} color={detail.correct ? "teal" : "red"} />
              {detail.error_type && <AnalysisMeta icon={IconAlertCircle} value={errorTypeLabel(detail.error_type)} color="red" />}
            </Group>
            <Group justify="space-between" gap="xs" wrap="wrap">
              <Text size="xs" c="dimmed">{detail.model} · {variantLabel(detail.benchmark, detail.modulation, detail.seed)}</Text>
              {onSeedSelect && seedChoices.length > 1 && (
                <Select
                  size="xs"
                  w={230}
                  aria-label="Seed"
                  data={seedChoices.map((row) => ({
                    value: String(row.result_id),
                    label: seedOutcomeLabel(row),
                  }))}
                  value={String(detail.result_id)}
                  onChange={(value) => {
                    const row = seedChoices.find((choice) => String(choice.result_id) === value);
                    if (row) onSeedSelect(row);
                  }}
                  allowDeselect={false}
                />
              )}
            </Group>
          </Stack>
          <Group gap={6} wrap="wrap">
            <TokenBadge label="prompt" value={detail.prompt_tokens} />
            <TokenBadge label="completion" value={detail.completion_tokens} />
            <TokenBadge label="total" value={detail.total_tokens} />
            <TokenBadge label="reasoning" value={detail.reasoning_tokens} />
            <TokenBadge label="judge reasoning" value={detail.judge_reasoning_tokens} />
            <TokenBadge label="time (s)" value={detail.time == null ? null : Number(detail.time.toFixed(3))} />
          </Group>
          {detail.judge_evaluation && (
            <Paper p="md" withBorder className="prism-judge-decision">
              <Stack gap="xs">
                <Group justify="space-between">
                  <Text fw={800} size="sm">Judge decision</Text>
                  {verdict != null && <AnalysisMeta icon={verdict ? IconCheck : IconX} value={verdict ? "Correct" : "Incorrect"} color={verdict ? "teal" : "red"} />}
                </Group>
                <Divider />
                <Prose text={reasoning || detail.judge_evaluation} empty="No judge evaluation stored." />
              </Stack>
            </Paper>
          )}
          {detail.error_type !== "provider_error" &&
            ((detail.deterministic_correct ?? detail.correct) === false ||
              detail.judge_correct != null ||
              detail.judge_evaluation != null ||
              detail.judge_used) &&
            onReview && (
              <HumanReviewControl
                detail={detail}
                loading={reviewing}
                onReview={onReview}
              />
            )}
          <Section title="Question"><Prose text={detail.question} empty="No question stored." /></Section>
          <Grid gutter="sm">
            <Grid.Col span={{ base: 12, md: compact ? 12 : 6 }}>
              <Section title="Expected Answer" className="prism-answer-box-expected"><Prose text={detail.truth} empty="No expected answer stored." /></Section>
            </Grid.Col>
            <Grid.Col span={{ base: 12, md: compact ? 12 : 6 }}>
              <Section title="Prediction" className="prism-answer-box-prediction"><Prose text={detail.prediction} empty="No prediction stored." /></Section>
            </Grid.Col>
          </Grid>
          {(detail.error_message || detail.error_details) && (
            <Section title="Error Details">
              {detail.error_message && <Text size="sm">{detail.error_message}</Text>}
              {detail.error_details && <Code block>{detail.error_details}</Code>}
            </Section>
          )}
          <Accordion key={detail.result_id} variant="separated" className="prism-analysis-secondary-details" defaultValue={detail.thinking.trim() ? "thinking" : null}>
            <Accordion.Item value="thinking">
              <Accordion.Control><Text fw={700} size="xs" tt="uppercase">Model thinking</Text></Accordion.Control>
              <Accordion.Panel><Prose text={detail.thinking} empty="No model thinking stored for this result." /></Accordion.Panel>
            </Accordion.Item>
            <Accordion.Item value="context">
              <Accordion.Control><Text fw={700} size="xs" tt="uppercase">Run context</Text></Accordion.Control>
              <Accordion.Panel><Code block>{detail.system_prompt || "No system prompt stored."}</Code></Accordion.Panel>
            </Accordion.Item>
          </Accordion>
        </Stack>
      </ScrollArea>
    </Card>
  );
}

function HumanReviewControl({
  detail,
  loading,
  onReview,
}: {
  detail: ResultDetail;
  loading: boolean;
  onReview: (verdict: boolean | null) => void;
}) {
  return (
    <Paper p="md" withBorder>
      <Stack gap="xs">
        <Group justify="space-between" align="center" wrap="wrap">
          <Stack gap={2}>
            <Text fw={800} size="sm">Human review</Text>
            <Text size="xs" c="dimmed">
              Your decision overrides the strict evaluator and judge without changing their records.
            </Text>
          </Stack>
          {detail.human_correct != null && (
            <Badge color={detail.human_correct ? "teal" : "red"} variant="light">
              {detail.human_correct ? "Corrected to correct" : "Confirmed incorrect"}
            </Badge>
          )}
        </Group>
        <Group grow>
          <Button
            color={detail.human_correct === true ? "teal.9" : "teal"}
            variant={detail.human_correct === true ? "filled" : "light"}
            leftSection={<IconCheck size={16} />}
            loading={loading && detail.human_correct !== true}
            disabled={loading}
            onClick={() => onReview(true)}
          >
            Actually correct (C)
          </Button>
          <Button
            color={detail.human_correct === false ? "red.9" : "red"}
            variant={detail.human_correct === false ? "filled" : "light"}
            leftSection={<IconX size={16} />}
            loading={loading && detail.human_correct !== false}
            disabled={loading}
            onClick={() => onReview(false)}
          >
            Confirm incorrect (X)
          </Button>
        </Group>
        {detail.human_correct != null && (
          <Button
            size="xs"
            variant="subtle"
            color="gray"
            disabled={loading}
            onClick={() => onReview(null)}
          >
            Clear human review
          </Button>
        )}
      </Stack>
    </Paper>
  );
}

function MissingComparison({ runId }: { runId: number }) {
  return <Card h={{ base: "auto", lg: "calc(100dvh - 236px)" }} mih={{ base: 380, lg: 520 }}><Group justify="center" h="100%" mih={240}><Text c="dimmed" ta="center">No matching question was found in run #{runId}.</Text></Group></Card>;
}

function CollapsedRail({ label, onExpand }: { label: string; onExpand: () => void }) {
  return (
    <Paper withBorder h="100%" mih={80} p={6}>
      <Stack align="center" gap="xs">
        <Tooltip label={`Expand ${label.toLowerCase()}`} position="right">
          <ActionIcon variant="subtle" onClick={onExpand}><IconChevronRight size={18} /></ActionIcon>
        </Tooltip>
        <Text size="xs" fw={700} c="dimmed" style={{ writingMode: "vertical-rl", transform: "rotate(180deg)" }}>{label}</Text>
      </Stack>
    </Paper>
  );
}

function Section({ title, children, className }: { title: string; children: React.ReactNode; className?: string }) {
  return <Paper p="sm" withBorder className={`prism-analysis-section ${className ?? ""}`}><Stack gap={6}><Text fw={700} size="xs" tt="uppercase" c="dimmed">{title}</Text>{children}</Stack></Paper>;
}

function Prose({ text, empty }: { text: string | null | undefined; empty: string }) {
  return text ? <MarkdownContent content={text} /> : <Text size="sm" c="dimmed">{empty}</Text>;
}

function AnalysisMeta({ icon: IconComponent, value, color }: { icon: Icon; value: string; color?: "teal" | "red" }) {
  return (
    <Group gap={5} wrap="nowrap">
      <IconComponent size={14} stroke={1.8} color={color ? `var(--mantine-color-${color}-6)` : "var(--mantine-color-dimmed)"} />
      <Text size="xs" fw={color ? 700 : 600} c={color ?? "dimmed"} style={{ whiteSpace: "nowrap" }}>{value}</Text>
    </Group>
  );
}

function TokenBadge({ label, value }: { label: string; value: number | null }) {
  return <span className="prism-token-chip"><span style={{ opacity: 0.65, textTransform: "uppercase", marginRight: 4 }}>{label}:</span><b>{value ?? "n/a"}</b></span>;
}

function enumParam<T extends string>(value: string | null, allowed: T[], fallback: T): T {
  return allowed.includes(value as T) ? value as T : fallback;
}

function numberParam(value: string | null): number | null {
  if (!value) return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

function formatPercent(value: number | null): string {
  return value == null ? "n/a" : `${(value * 100).toFixed(1)}%`;
}

function formatNumber(value: number | null): string {
  return value == null ? "n/a" : Number.isInteger(value) ? String(value) : value.toFixed(1);
}

function groupRuns(runs: AnalysisRunSummary[], browseBy: "model" | "benchmark"): [string, AnalysisRunSummary[]][] {
  const groups = new Map<string, AnalysisRunSummary[]>();
  for (const run of runs) {
    const key = browseBy === "model" ? run.model : run.benchmark;
    groups.set(key, [...(groups.get(key) ?? []), run]);
  }
  return [...groups.entries()].sort(([a], [b]) => a.localeCompare(b));
}
