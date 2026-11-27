import { Card, Code, ScrollArea, Stack, Table, Title } from "@mantine/core";
import { useEffect, useMemo, useState } from "react";
import { AccuracyPill } from "../../../components/AccuracyPill";
import {
  CompactMetricBreakdown,
  CompactMetrics,
} from "../../../components/CompactMetrics";
import { formatThrownError } from "../../../lib/errors";
import { loadAllRuns } from "../../../lib/loader";
import {
  perRunGroupSummary,
  summaryKpis,
  type RunGroupSummary,
} from "../../../lib/metrics";
import type { AnalysisRunSummary, SampleRow } from "../../../lib/types";
import { RunOverviewModal } from "../components/RunOverviewModal";
import { SortableTh } from "../components/SortableTh";

type SortKey =
  | "runId"
  | "benchmark"
  | "modulation"
  | "model"
  | "seeds"
  | "samples"
  | "strictAccuracy"
  | "accuracy"
  | "avgTime";

export function OverviewPanel({
  rows,
  onRunDeleted,
}: {
  rows: SampleRow[];
  onRunDeleted: () => void;
}) {
  const k = summaryKpis(rows);
  const combo = perRunGroupSummary(rows);
  const formatUnjudged =
    k.formatIssues - k.formatAccepted - k.formatRejected - k.formatJudgeErrors;

  const [sort, setSort] = useState<{ key: SortKey; dir: "asc" | "desc" }>({
    key: "benchmark",
    dir: "asc",
  });
  const [selected, setSelected] = useState<RunGroupSummary | null>(null);
  const [runSummaries, setRunSummaries] = useState<AnalysisRunSummary[] | null>(null);
  const [summaryError, setSummaryError] = useState<string | null>(null);

  useEffect(() => {
    if (!selected || runSummaries || summaryError) return;
    loadAllRuns()
      .then(setRunSummaries)
      .catch((error) => setSummaryError(formatThrownError(error)));
  }, [runSummaries, selected, summaryError]);

  const sorted = useMemo(() => {
    const arr = [...combo];
    arr.sort((a, b) => {
      const va = a[sort.key];
      const vb = b[sort.key];
      const cmp =
        typeof va === "number"
          ? (va as number) - (vb as number)
          : String(va).localeCompare(String(vb));
      return sort.dir === "asc" ? cmp : -cmp;
    });
    return arr;
  }, [combo, sort]);

  function toggle(key: SortKey) {
    setSort((prev) =>
      prev.key === key
        ? { key, dir: prev.dir === "asc" ? "desc" : "asc" }
        : { key, dir: "asc" }
    );
  }

  return (
    <Stack gap="lg">
      <CompactMetrics
        metrics={[
          { label: "Samples", value: k.samples.toLocaleString() },
          {
            label: "Strict Accuracy",
            value: `${(k.strictAccuracy * 100).toFixed(1)}%`,
          },
          {
            label: "Adjudicated Accuracy",
            value: `${(k.accuracy * 100).toFixed(1)}%`,
            tone: "teal",
          },
          {
            label: "Format Issues",
            value: k.formatIssues.toLocaleString(),
            hint: (
              <CompactMetricBreakdown
                items={[
                  { value: k.formatAccepted, label: "accepted", color: "teal" },
                  { value: k.formatRejected, label: "rejected", color: "red" },
                  { value: formatUnjudged, label: "unjudged", color: "dimmed" },
                  { value: k.formatJudgeErrors, label: "judge failed", color: "yellow" },
                ]}
              />
            ),
          },
          { label: "Avg. Time / Sample", value: `${k.avgTime.toFixed(2)} s` },
          {
            label: "Combinations",
            value: k.nCombos,
            hint: (
              <CompactMetricBreakdown
                items={[
                  { value: k.nBenchmarks, label: "benchmarks" },
                  { value: k.nModulations, label: "modulations" },
                  { value: k.nModels, label: "models" },
                ]}
              />
            ),
          },
        ]}
      />

      <Card shadow="none">
        <Title order={5} mb="sm">
          Per Combination
        </Title>
        <ScrollArea
          h={{ base: 420, md: 560 }}
          type="auto"
          offsetScrollbars
          className="prism-overview-scroll"
          aria-label="Per combination results"
        >
          <Table
            striped
            highlightOnHover
            withTableBorder={false}
            stickyHeader
            horizontalSpacing="md"
            verticalSpacing="sm"
            className="prism-data-table prism-overview-table"
          >
            <Table.Thead>
              <Table.Tr>
                <SortableTh
                  label="Runs"
                  active={sort.key === "runId" ? sort.dir : undefined}
                  onClick={() => toggle("runId")}
                />
                <SortableTh
                  label="Benchmark"
                  active={sort.key === "benchmark" ? sort.dir : undefined}
                  onClick={() => toggle("benchmark")}
                />
                <SortableTh
                  label="Modulation"
                  active={sort.key === "modulation" ? sort.dir : undefined}
                  onClick={() => toggle("modulation")}
                />
                <SortableTh
                  label="Model"
                  active={sort.key === "model" ? sort.dir : undefined}
                  onClick={() => toggle("model")}
                />
                <SortableTh
                  label="Seeds"
                  active={sort.key === "seeds" ? sort.dir : undefined}
                  onClick={() => toggle("seeds")}
                  align="right"
                />
                <SortableTh
                  label="Samples"
                  active={sort.key === "samples" ? sort.dir : undefined}
                  onClick={() => toggle("samples")}
                  align="right"
                />
                <SortableTh
                  label="Strict Accuracy"
                  active={sort.key === "strictAccuracy" ? sort.dir : undefined}
                  onClick={() => toggle("strictAccuracy")}
                />
                <SortableTh
                  label="Adjudicated Accuracy"
                  active={sort.key === "accuracy" ? sort.dir : undefined}
                  onClick={() => toggle("accuracy")}
                />
                <SortableTh
                  label="Avg. Time"
                  active={sort.key === "avgTime" ? sort.dir : undefined}
                  onClick={() => toggle("avgTime")}
                  align="right"
                />
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {sorted.map((c: RunGroupSummary) => (
                <Table.Tr
                  key={`${c.runId}|${c.benchmark}|${c.modulation}|${c.model}`}
                  tabIndex={0}
                  role="button"
                  aria-label={`Open overview for runs ${c.runIds.join(", ")}`}
                  style={{ cursor: "pointer" }}
                  onClick={() => setSelected(c)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" || event.key === " ") {
                      event.preventDefault();
                      setSelected(c);
                    }
                  }}
                >
                  <Table.Td>{formatRunIds(c.runIds)}</Table.Td>
                  <Table.Td>{c.benchmark}</Table.Td>
                  <Table.Td>{c.modulation}</Table.Td>
                  <Table.Td>
                    <Code>{c.model}</Code>
                  </Table.Td>
                  <Table.Td ta="right">{c.seeds}</Table.Td>
                  <Table.Td ta="right">{c.samples}</Table.Td>
                  <Table.Td>
                    <AccuracyPill value={c.strictAccuracy} />
                  </Table.Td>
                  <Table.Td>
                    <AccuracyPill value={c.accuracy} />
                  </Table.Td>
                  <Table.Td ta="right">{c.avgTime.toFixed(2)} s</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </ScrollArea>
      </Card>
      <RunOverviewModal
        key={selected ? `${selected.benchmark}|${selected.modulation}|${selected.model}` : "none"}
        group={selected}
        rows={rows}
        runSummaries={runSummaries}
        summaryError={summaryError}
        onClose={() => setSelected(null)}
        onDeleted={onRunDeleted}
      />
    </Stack>
  );
}

function formatRunIds(runIds: number[]): string {
  const shown = runIds.slice(0, 3).join(", ");
  return runIds.length > 3 ? `${shown} +${runIds.length - 3}` : shown;
}
