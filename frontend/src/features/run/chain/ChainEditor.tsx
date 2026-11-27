import { useState } from "react";
import { Link } from "react-router-dom";
import {
  ActionIcon,
  Anchor,
  Badge,
  Button,
  Group,
  Modal,
  Progress,
  ScrollArea,
  Select,
  Stack,
  Table,
  Text,
  Tooltip,
} from "@mantine/core";
import {
  IconArrowDown,
  IconArrowUp,
  IconPlayerPlay,
  IconPlus,
  IconTemplate,
  IconTrash,
  IconX,
} from "@tabler/icons-react";
import type { RunChain, RunChainStep, RunJob, RunJobState, RunTemplate } from "../../../lib/types";
import { useRunStatus } from "../status/RunStatusContext";
import {
  completedSteps,
  describeExecution,
  describeRange,
  describeSeeds,
  isChainActive,
  moveItem,
  stepDrafts,
  type StepDraft,
} from "./chainSteps";
import { StepModulations } from "./StepModulations";

const STATE_COLOR: Record<RunJobState, string> = {
  queued: "yellow",
  running: "blue",
  done: "teal",
  error: "red",
  cancelled: "gray",
};

export function ChainEditor({
  chain,
  templates,
  currentStep,
  onUpdateSteps,
  onStart,
  onDelete,
}: {
  chain: RunChain;
  templates: RunTemplate[];
  /** The selection above as a step, or null while it is incomplete. */
  currentStep: StepDraft | null;
  onUpdateSteps: (steps: StepDraft[]) => Promise<unknown>;
  onStart: () => Promise<unknown>;
  onDelete: () => Promise<unknown>;
}) {
  const { status } = useRunStatus();
  const [templateId, setTemplateId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [starting, setStarting] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const active = isChainActive(chain);
  const drafts = stepDrafts(chain.steps);

  async function withBusy(action: () => Promise<unknown>) {
    setBusy(true);
    await action();
    setBusy(false);
  }

  async function start() {
    setStarting(true);
    await onStart();
    setStarting(false);
  }

  function addStep(step: StepDraft) {
    void withBusy(() => onUpdateSteps([...drafts, step]));
  }

  function addTemplate(id: string | null) {
    const template = templates.find((item) => String(item.id) === id);
    setTemplateId(null);
    if (template) addStep({ label: template.name, config: template.config });
  }

  return (
    <Stack gap="sm">
      <Modal
        opened={confirmDelete}
        onClose={() => setConfirmDelete(false)}
        title="Delete chain?"
        centered
      >
        <Stack>
          <Text size="sm">
            <b>{chain.name}</b> and its steps are removed. Results of runs it already
            started stay available.
          </Text>
          <Group justify="flex-end">
            <Button variant="default" onClick={() => setConfirmDelete(false)}>Cancel</Button>
            <Button color="red" onClick={() => void withBusy(onDelete)}>Delete</Button>
          </Group>
        </Stack>
      </Modal>

      {chain.steps.length === 0 ? (
        <Text size="sm" c="dimmed">
          No steps yet. Add the selection above or a saved template. Steps run one after
          another.
        </Text>
      ) : (
        <ScrollArea type="auto" offsetScrollbars>
          <Table miw={720} verticalSpacing="xs">
            <Table.Thead>
              <Table.Tr>
                <Table.Th>#</Table.Th>
                <Table.Th>Step</Table.Th>
                <Table.Th>Benchmarks</Table.Th>
                <Table.Th>Modulations</Table.Th>
                <Table.Th>Seeds</Table.Th>
                <Table.Th>Range</Table.Th>
                <Table.Th>Status</Table.Th>
                <Table.Th />
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {chain.steps.map((step, index) => (
                <StepRow
                  key={step.id}
                  step={step}
                  activeJob={status?.active?.job_id === step.job?.job_id ? status?.active : null}
                  editable={!active && !busy}
                  isFirst={index === 0}
                  isLast={index === chain.steps.length - 1}
                  onMove={(offset) =>
                    void withBusy(() => onUpdateSteps(moveItem(drafts, index, offset)))
                  }
                  onRemove={() =>
                    void withBusy(() =>
                      onUpdateSteps(drafts.filter((draft) => draft.id !== step.id))
                    )
                  }
                />
              ))}
            </Table.Tbody>
          </Table>
        </ScrollArea>
      )}

      <Group justify="space-between" gap="xs">
        <Group gap="xs">
          <Tooltip
            label="Complete the selection above first"
            disabled={currentStep !== null}
          >
            <Button
              size="xs"
              variant="light"
              leftSection={<IconPlus size={14} />}
              disabled={active || busy || currentStep === null}
              onClick={() => currentStep && addStep(currentStep)}
            >
              Add current selection
            </Button>
          </Tooltip>
          <Select
            size="xs"
            w={220}
            aria-label="Add step from template"
            placeholder={templates.length ? "Add from template" : "No templates yet"}
            leftSection={<IconTemplate size={14} />}
            data={templates.map((template) => ({ value: String(template.id), label: template.name }))}
            value={templateId}
            onChange={addTemplate}
            disabled={active || busy || !templates.length}
            searchable
          />
        </Group>
        <Group gap="xs">
          <Text size="xs" c="dimmed">
            {chain.steps.length > 0 && `${completedSteps(chain)}/${chain.steps.length} done`}
          </Text>
          <Button
            size="xs"
            variant="default"
            leftSection={<IconTrash size={14} />}
            disabled={active}
            onClick={() => setConfirmDelete(true)}
          >
            Delete chain
          </Button>
          <Button
            size="sm"
            leftSection={<IconPlayerPlay size={17} />}
            disabled={active || chain.steps.length === 0}
            loading={starting}
            onClick={() => void start()}
          >
            {active ? "Chain running" : "Start chain"}
          </Button>
        </Group>
      </Group>
    </Stack>
  );
}

function StepRow({
  step,
  activeJob,
  editable,
  isFirst,
  isLast,
  onMove,
  onRemove,
}: {
  step: RunChainStep;
  activeJob: RunJob | null | undefined;
  editable: boolean;
  isFirst: boolean;
  isLast: boolean;
  onMove: (offset: -1 | 1) => void;
  onRemove: () => void;
}) {
  const { config, job } = step;
  const progress = activeJob?.overall?.total
    ? (activeJob.overall.completed / activeJob.overall.total) * 100
    : null;

  return (
    <Table.Tr>
      <Table.Td>{step.position}</Table.Td>
      <Table.Td>
        <Text size="sm" fw={600}>{step.label}</Text>
        <Text size="xs" c="dimmed">
          {config.provider} · {config.models.join(", ")} · {describeExecution(config)}
        </Text>
      </Table.Td>
      <Table.Td><Text size="sm">{config.benchmarks.join(", ")}</Text></Table.Td>
      <Table.Td><StepModulations modulations={config.modulations} /></Table.Td>
      <Table.Td><Text size="sm">{describeSeeds(config)}</Text></Table.Td>
      <Table.Td><Text size="sm">{describeRange(config)}</Text></Table.Td>
      <Table.Td miw={140}>
        {job ? (
          <Stack gap={4}>
            <Badge color={STATE_COLOR[job.state]} variant="light" w="fit-content">
              {job.state}
            </Badge>
            {progress !== null && <Progress value={progress} size="sm" />}
            {job.state === "error" && job.message && (
              <Text size="xs" c="red" lineClamp={2} maw={220} title={job.message}>
                {job.message}
              </Text>
            )}
            {job.run_ids.length > 0 && (
              <Group gap={6}>
                {job.run_ids.map((runId) => (
                  <Anchor key={runId} component={Link} to={`/analysis?run=${runId}`} size="xs">
                    #{runId}
                  </Anchor>
                ))}
              </Group>
            )}
          </Stack>
        ) : (
          <Text size="xs" c="dimmed">Not run yet</Text>
        )}
      </Table.Td>
      <Table.Td>
        <Group gap={2} wrap="nowrap">
          <ActionIcon
            variant="subtle"
            color="gray"
            aria-label="Move step up"
            disabled={!editable || isFirst}
            onClick={() => onMove(-1)}
          >
            <IconArrowUp size={15} />
          </ActionIcon>
          <ActionIcon
            variant="subtle"
            color="gray"
            aria-label="Move step down"
            disabled={!editable || isLast}
            onClick={() => onMove(1)}
          >
            <IconArrowDown size={15} />
          </ActionIcon>
          <ActionIcon
            variant="subtle"
            color="gray"
            aria-label="Remove step"
            disabled={!editable}
            onClick={onRemove}
          >
            <IconX size={15} />
          </ActionIcon>
        </Group>
      </Table.Td>
    </Table.Tr>
  );
}
