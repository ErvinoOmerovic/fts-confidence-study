import {
  Badge,
  Box,
  Card,
  Checkbox,
  Code,
  Divider,
  Drawer,
  Grid,
  Group,
  ScrollArea,
  Select,
  Stack,
  Table,
  Text,
  Title,
} from "@mantine/core";
import { IconAlertTriangle, IconMoodSmile } from "@tabler/icons-react";
import { useState } from "react";
import { EmptyState } from "../../../components/EmptyState";
import { ModulationGroupSelect } from "../../../components/ModulationGroupSelect";
import { useModulationGroups } from "../../../lib/modulationDefinitions";
import { errorIntersection, rowSeed } from "../../../lib/metrics";
import type { SampleRow } from "../../../lib/types";
import { errorTypeLabel } from "../format";
import { isPlainModulation } from "../../../lib/seeds";

export function ExplorerPanel({
  rows,
  selBenchmarks,
  selModulations,
}: {
  rows: SampleRow[];
  selBenchmarks: string[];
  selModulations: string[];
}) {
  const [onlyErrors, setOnlyErrors] = useState(false);
  const [onlyProviderErrors, setOnlyProviderErrors] = useState(false);
  const [requestedBm, setRequestedBm] = useState<string | null>(null);
  const [requestedMod, setRequestedMod] = useState<string | null>(null);
  const modulationGroups = useModulationGroups(selModulations);
  const [selectedRow, setSelectedRow] = useState<SampleRow | null>(null);
  const bm =
    requestedBm && selBenchmarks.includes(requestedBm)
      ? requestedBm
      : selBenchmarks[0] ?? "";
  const mod =
    requestedMod && selModulations.includes(requestedMod)
      ? requestedMod
      : selModulations[0] ?? "";

  const sub = rows.reduce<SampleRow[]>((matches, r) => {
    if (
      r.benchmark === bm &&
      r.modulation === mod &&
      (!onlyErrors || !r.correct) &&
      (!onlyProviderErrors || r.error_type)
    ) {
      matches.push(r);
    }
    return matches;
  }, []);
  sub.sort(
    (a, b) => a.index - b.index || a.model.localeCompare(b.model) || rowSeed(a) - rowSeed(b)
  );
  const hard = errorIntersection(rows, bm, mod);
  const hasProviderErrors = sub.some((r) => r.error_type != null);
  const hasJudgeInfo = sub.some((r) => r.judge_used);

  return (
    <Stack gap="lg">
      <Drawer
        opened={selectedRow !== null}
        onClose={() => setSelectedRow(null)}
        position="right"
        size="lg"
        title={selectedRow ? `Sample #${selectedRow.index} · ${selectedRow.model}` : "Sample details"}
      >
        {selectedRow && (
          <Stack gap="md">
            <Detail label="Question" value={selectedRow.question} />
            <Divider />
            <Grid>
              <Grid.Col span={6}><Detail label="Reference answer" value={selectedRow.truth} mono /></Grid.Col>
              <Grid.Col span={6}><Detail label="Result" value={selectedRow.correct ? "Correct" : "Incorrect"} /></Grid.Col>
            </Grid>
            <Detail label="Model prediction" value={selectedRow.prediction || "No prediction returned."} />
            {selectedRow.judge_evaluation && <Detail label="Judge evaluation" value={judgeSummary(selectedRow.judge_evaluation)} />}
            {selectedRow.error_message && <Detail label="Error" value={[selectedRow.error_message, selectedRow.error_details].filter(Boolean).join(" ")} />}
            <Group gap="xs">
              <Badge variant="light">{selectedRow.benchmark}</Badge>
              <Badge variant="light" color="prism">
                {selectedRow.modulation}
                {isPlainModulation(selectedRow.modulation) ? "" : ` · seed ${rowSeed(selectedRow)}`}
              </Badge>
              <Badge variant="outline" color="gray">{selectedRow.time?.toFixed(3) ?? "n/a"} s</Badge>
            </Group>
          </Stack>
        )}
      </Drawer>
      <Card>
        <Grid gutter="md" align="end">
          <Grid.Col span={{ base: 12, md: 4 }}>
            <Select
              label="Benchmark"
              data={selBenchmarks}
              value={bm}
              onChange={setRequestedBm}
            />
          </Grid.Col>
          <Grid.Col span={{ base: 12, md: 4 }}>
            <ModulationGroupSelect
              mode="single"
              label="Modulation"
              groups={modulationGroups}
              value={mod || null}
              onChange={setRequestedMod}
            />
          </Grid.Col>
          <Grid.Col span={{ base: 12, md: 4 }}>
            <Group align="center" gap="lg" h="100%" pb={6}>
              <Checkbox
                label="Only incorrect answers"
                checked={onlyErrors}
                onChange={(e) => setOnlyErrors(e.currentTarget.checked)}
              />
              <Checkbox
                label="Only provider / format errors"
                checked={onlyProviderErrors}
                onChange={(e) => setOnlyProviderErrors(e.currentTarget.checked)}
              />
            </Group>
          </Grid.Col>
        </Grid>
      </Card>

      <Card>
        <Title order={5} mb="sm">
          Individual Predictions · {bm} / {mod} · {sub.length} rows
        </Title>
        <ScrollArea h={420} type="auto" offsetScrollbars>
          <Table striped highlightOnHover withTableBorder={false} stickyHeader className="prism-data-table">
            <Table.Thead>
              <Table.Tr>
                <Table.Th>#</Table.Th>
                <Table.Th>Model</Table.Th>
                <Table.Th>Question</Table.Th>
                <Table.Th>Truth</Table.Th>
                <Table.Th>Prediction</Table.Th>
                <Table.Th>Correct</Table.Th>
                {hasJudgeInfo && <Table.Th>Evaluation</Table.Th>}
                {hasProviderErrors && <Table.Th>Error</Table.Th>}
                <Table.Th ta="right">Time (s)</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {sub.map((r, i) => (
                <Table.Tr
                  key={`${r.index}-${r.model}-${i}`}
                  tabIndex={0}
                  onClick={() => setSelectedRow(r)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" || event.key === " ") {
                      event.preventDefault();
                      setSelectedRow(r);
                    }
                  }}
                  style={{ cursor: "pointer" }}
                  aria-label={`Open details for sample ${r.index}, ${r.model}`}
                >
                  <Table.Td>{r.index}</Table.Td>
                  <Table.Td>
                    <Code>{r.model}</Code>
                  </Table.Td>
                  <Table.Td
                    style={{
                      maxWidth: 340,
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      whiteSpace: "nowrap",
                    }}
                    title={r.question}
                  >
                    {r.question}
                  </Table.Td>
                  <Table.Td>{r.truth}</Table.Td>
                  <Table.Td
                    style={{
                      maxWidth: 340,
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      whiteSpace: "nowrap",
                    }}
                    title={r.prediction}
                  >
                    {r.prediction}
                  </Table.Td>
                  <Table.Td>
                    {r.correct ? (
                      <Badge color="teal" variant="light">
                        yes
                      </Badge>
                    ) : (
                      <Badge color="red" variant="light">
                        no
                      </Badge>
                    )}
                  </Table.Td>
                  {hasJudgeInfo && (
                    <Table.Td>
                      {r.judge_error ? (
                        <Stack gap={2} maw={280}>
                          <Badge color="red" variant="light" w="fit-content">
                            Judge failed
                          </Badge>
                          <Text size="xs" c="dimmed" lineClamp={2} title={r.judge_error}>
                            {r.judge_error}
                          </Text>
                        </Stack>
                      ) : r.judge_used ? (
                        <Stack gap={2} maw={280}>
                          <Badge color="blue" variant="light" w="fit-content">
                            LLM judge
                          </Badge>
                          {r.judge_evaluation && (
                            <Text
                              size="xs"
                              c="dimmed"
                              lineClamp={2}
                              title={r.judge_evaluation}
                            >
                              {judgeSummary(r.judge_evaluation)}
                            </Text>
                          )}
                        </Stack>
                      ) : (
                        <Text size="xs" c="dimmed">
                          Universal check
                        </Text>
                      )}
                    </Table.Td>
                  )}
                  {hasProviderErrors && (
                    <Table.Td title={r.error_message ?? ""}>
                      {r.error_type ? (
                        <Badge color="red" variant="light">
                          {errorTypeLabel(r.error_type)}
                        </Badge>
                      ) : (
                        "n/a"
                      )}
                    </Table.Td>
                  )}
                  <Table.Td
                    ta="right"
                    style={{
                      fontFamily: "var(--mantine-font-family-monospace)",
                    }}
                  >
                    {r.time == null ? "n/a" : r.time.toFixed(3)}
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </ScrollArea>
      </Card>

      <Card>
        <Group mb="sm" gap="xs">
          <IconAlertTriangle size={18} color="var(--mantine-color-orange-6)" />
          <Title order={5}>Stress Items · all models incorrect</Title>
        </Group>
        {hard.length === 0 ? (
          <EmptyState
            icon={IconMoodSmile}
            title="No shared errors"
            color="teal"
          />
        ) : (
          <Stack gap="xs">
            {hard.map((h) => (
              <Box
                key={h.index}
                p="sm"
                style={{
                  border: "1px solid var(--mantine-color-default-border)",
                  borderRadius: 8,
                  background: "var(--mantine-color-default)",
                }}
              >
                <Group justify="space-between" wrap="nowrap">
                  <Group gap="sm" wrap="nowrap">
                    <Badge variant="light" color="gray" radius="sm">
                      #{h.index}
                    </Badge>
                    <Text size="sm">
                      Truth: <Code>{h.truth}</Code>
                    </Text>
                  </Group>
                  <Text size="xs" c="dimmed">
                    {h.total} models · 0 correct
                  </Text>
                </Group>
              </Box>
            ))}
          </Stack>
        )}
      </Card>
    </Stack>
  );
}

function Detail({ label, value, mono = false }: { label: string; value: string; mono?: boolean }) {
  return (
    <Stack gap={4}>
      <Text size="xs" c="dimmed" fw={700} tt="uppercase" style={{ letterSpacing: "0.08em" }}>{label}</Text>
      {mono ? <Code>{value}</Code> : <Text style={{ whiteSpace: "pre-wrap" }}>{value}</Text>}
    </Stack>
  );
}

function judgeSummary(evaluation: string): string {
  try {
    const parsed: unknown = JSON.parse(evaluation);
    if (parsed && typeof parsed === "object" && "reasoning" in parsed) {
      const reasoning = (parsed as { reasoning?: unknown }).reasoning;
      if (typeof reasoning === "string" && reasoning.trim()) return reasoning;
    }
  } catch {
    // Judge providers may return explanatory text around or instead of JSON.
  }
  return evaluation;
}
