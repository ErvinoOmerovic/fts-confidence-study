import { useState } from "react";
import {
  Alert,
  Badge,
  Button,
  Card,
  Code,
  Grid,
  Group,
  Modal,
  MultiSelect,
  Paper,
  Stack,
  Text,
  Textarea,
  TextInput,
  Title,
} from "@mantine/core";
import { IconEdit, IconWand, IconX } from "@tabler/icons-react";
import type { ModulationDefinitionOption, RunOptions } from "../../../lib/types";
import { ModulationGroupSelect } from "../../../components/ModulationGroupSelect";
import { groupModulations } from "../../../lib/modulationGroups";
import { ModulationLibrary } from "./ModulationLibrary";

export function ModulationsTabContent({
  options,
  createErr,
  createMsg,
  definitionName,
  definitionSystemText,
  editingDefinitionName,
  definitionProblems,
  creatingDefinition,
  modulationBenchmarkOptions,
  modulationBenchmarks,
  modulationSteps,
  modulationSeeds,
  modulationSeedsText,
  newModulationName,
  existingVariants,
  creationProblems,
  creatingModulations,
  modulationDefinitionDetails,
  onDefinitionNameChange,
  onDefinitionSystemTextChange,
  onCancelDefinitionEdit,
  onEditDefinition,
  onCreateDefinition,
  onModulationBenchmarksChange,
  onModulationStepsChange,
  onModulationSeedsTextChange,
  onCreateModulations,
}: {
  options: RunOptions | null;
  createErr: string | null;
  createMsg: string | null;
  definitionName: string;
  definitionSystemText: string;
  editingDefinitionName: string | null;
  definitionProblems: string[];
  creatingDefinition: boolean;
  modulationBenchmarkOptions: string[];
  modulationBenchmarks: string[];
  modulationSteps: string[];
  modulationSeeds: number[] | null;
  modulationSeedsText: string;
  newModulationName: string;
  existingVariants: string[];
  creationProblems: string[];
  creatingModulations: boolean;
  modulationDefinitionDetails: ModulationDefinitionOption[];
  onDefinitionNameChange: (value: string) => void;
  onDefinitionSystemTextChange: (value: string) => void;
  onCancelDefinitionEdit: () => void;
  onEditDefinition: (definition: ModulationDefinitionOption) => void;
  onCreateDefinition: () => void;
  onModulationBenchmarksChange: (value: string[]) => void;
  onModulationStepsChange: (value: string[]) => void;
  onModulationSeedsTextChange: (value: string) => void;
  onCreateModulations: (overwrite?: boolean) => void;
}) {
  const [confirmOverwriteOpen, setConfirmOverwriteOpen] = useState(false);

  function requestCreateModulations() {
    if (existingVariants.length) {
      setConfirmOverwriteOpen(true);
      return;
    }
    onCreateModulations(false);
  }

  function confirmOverwrite() {
    setConfirmOverwriteOpen(false);
    onCreateModulations(true);
  }

  return (
    <Stack gap="md">
      <Modal
        opened={confirmOverwriteOpen}
        onClose={() => setConfirmOverwriteOpen(false)}
        title="Regenerate existing variants?"
        centered
      >
        <Stack>
          <Text size="sm">
            These <Code>{newModulationName}</Code> variants already exist:{" "}
            {existingVariants.join(", ")}. Regenerating replaces them using the current
            definitions and creates the missing seeds; plain benchmarks remain unchanged.
          </Text>
          <Group justify="flex-end">
            <Button variant="default" onClick={() => setConfirmOverwriteOpen(false)}>
              Cancel
            </Button>
            <Button color="orange" onClick={confirmOverwrite}>
              Regenerate
            </Button>
          </Group>
        </Stack>
      </Modal>

      {createErr && <Alert color="red">{createErr}</Alert>}
      {createMsg && <Alert color="green">{createMsg}</Alert>}

      <Grid gutter="sm" align="stretch">
        <Grid.Col span={{ base: 12, lg: 8 }}>
          <Card h="100%" p="sm">
            <Group justify="space-between" mb="xs">
              <div>
                <Title order={5}>
                  {editingDefinitionName ? "Edit definition" : "New definition"}
                </Title>
                <Text size="xs" c="dimmed">
                  Add text to the end of a benchmark&apos;s system prompt.
                </Text>
              </div>
              {editingDefinitionName && (
                <Badge variant="light" color="violet">{editingDefinitionName}</Badge>
              )}
            </Group>

            <Grid gutter="xs" align="end">
              <Grid.Col span={{ base: 12, sm: 5 }}>
                <TextInput
                  label="Name"
                  size="xs"
                  placeholder="emotional"
                  value={definitionName}
                  disabled={editingDefinitionName !== null}
                  onChange={(event) => onDefinitionNameChange(event.currentTarget.value)}
                />
              </Grid.Col>
              <Grid.Col span={{ base: 12, sm: 7 }}>
                <Textarea
                  label="System prompt text"
                  size="xs"
                  placeholder="You are under significant time pressure."
                  value={definitionSystemText}
                  onChange={(event) =>
                    onDefinitionSystemTextChange(event.currentTarget.value)
                  }
                  minRows={1}
                  maxRows={4}
                  autosize
                />
              </Grid.Col>
            </Grid>

            <Group mt="xs" justify="space-between" align="center">
              <Text size="xs" c={definitionProblems.length ? "dimmed" : "green"}>
                {definitionProblems.length
                  ? definitionProblems.join(" · ")
                  : editingDefinitionName
                    ? "Existing variants will stay unchanged."
                    : "Ready to save."}
              </Text>
              <Group gap="xs">
                {editingDefinitionName && (
                  <Button
                    size="xs"
                    variant="default"
                    leftSection={<IconX size={14} />}
                    onClick={onCancelDefinitionEdit}
                  >
                    Cancel
                  </Button>
                )}
                <Button
                  size="xs"
                  leftSection={
                    editingDefinitionName ? <IconEdit size={14} /> : <IconWand size={14} />
                  }
                  onClick={onCreateDefinition}
                  disabled={!options || definitionProblems.length > 0}
                  loading={creatingDefinition}
                >
                  {editingDefinitionName ? "Save Changes" : "Save Definition"}
                </Button>
              </Group>
            </Group>
          </Card>
        </Grid.Col>

        <Grid.Col span={{ base: 12, lg: 4 }}>
          <Card h="100%" p="sm">
            <Group justify="space-between" mb="xs">
              <div>
                <Title order={5}>Build variant</Title>
                <Text size="xs" c="dimmed">Apply definitions left to right.</Text>
              </div>
              {existingVariants.length > 0 && (
                <Badge color="orange" variant="light">Will confirm</Badge>
              )}
            </Group>

            <Stack gap="xs">
              <MultiSelect
                label="Benchmarks"
                size="xs"
                data={modulationBenchmarkOptions}
                value={modulationBenchmarks}
                onChange={onModulationBenchmarksChange}
                searchable
                clearable
              />
              <ModulationGroupSelect
                mode="ordered"
                label="Modulations"
                size="xs"
                groups={groupModulations(modulationDefinitionDetails)}
                value={modulationSteps}
                onChange={onModulationStepsChange}
              />
              <TextInput
                label="Seeds"
                description="Separated by commas or spaces; each seed creates its own variant."
                size="xs"
                placeholder="0, 1, 2"
                value={modulationSeedsText}
                onChange={(event) => onModulationSeedsTextChange(event.currentTarget.value)}
                error={modulationSeeds === null ? "Enter one or more integers." : undefined}
              />
              <Paper withBorder p="xs" radius="md">
                <Group justify="space-between" gap="xs">
                  <Text size="xs" c="dimmed">Generated name</Text>
                  <Code>{newModulationName || "Select steps"}</Code>
                </Group>
              </Paper>
            </Stack>

            <Group mt="xs" justify="space-between" align="center">
              <Text size="xs" c={creationProblems.length ? "dimmed" : "green"}>
                {creationProblems.length ? creationProblems.join(" · ") : "Ready to create."}
              </Text>
              <Button
                size="xs"
                leftSection={<IconWand size={14} stroke={2.25} />}
                px="md"
                onClick={requestCreateModulations}
                disabled={!options || creationProblems.length > 0}
                loading={creatingModulations}
              >
                Create Variant
              </Button>
            </Group>
          </Card>
        </Grid.Col>
      </Grid>

      {options && (
        <ModulationLibrary
          benchmarks={options.benchmarks}
          seeds={options.seeds}
          definitions={modulationDefinitionDetails}
          onEditDefinition={onEditDefinition}
        />
      )}
    </Stack>
  );
}
