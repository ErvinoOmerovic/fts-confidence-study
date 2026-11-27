import { useState } from "react";
import { Alert, Button, Group, Select, Stack, Text, TextInput } from "@mantine/core";
import { IconPlus } from "@tabler/icons-react";
import type { RunTemplate } from "../../../lib/types";
import { ChainEditor } from "./ChainEditor";
import { isChainActive, type StepDraft } from "./chainSteps";
import { useRunChains } from "./useRunChains";

export function RunChainPanel({
  templates,
  currentStep,
}: {
  templates: RunTemplate[];
  currentStep: StepDraft | null;
}) {
  const { chains, loaded, error, createChain, updateSteps, deleteChain, startChain } =
    useRunChains();
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [newName, setNewName] = useState("");
  const [creating, setCreating] = useState(false);
  const selected = chains.find((chain) => chain.id === selectedId) ?? chains[0] ?? null;

  async function create() {
    setCreating(true);
    const created = await createChain(newName.trim());
    if (created) {
      setSelectedId(created.id);
      setNewName("");
    }
    setCreating(false);
  }

  return (
    <Stack gap="sm">
      {error && <Alert color="red">{error}</Alert>}
      <Group gap="xs" align="flex-end">
        <Select
          size="xs"
          w={260}
          label="Chain"
          placeholder={chains.length ? "Choose a chain" : "No chains yet"}
          data={chains.map((chain) => ({
            value: String(chain.id),
            label: isChainActive(chain) ? `${chain.name} · running` : chain.name,
          }))}
          value={selected ? String(selected.id) : null}
          onChange={(value) => value && setSelectedId(Number(value))}
          allowDeselect={false}
          disabled={!chains.length}
        />
        <TextInput
          size="xs"
          w={220}
          label="New chain"
          placeholder="e.g. Tone study"
          value={newName}
          onChange={(event) => setNewName(event.currentTarget.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && newName.trim()) void create();
          }}
        />
        <Button
          size="xs"
          variant="default"
          leftSection={<IconPlus size={14} />}
          onClick={create}
          loading={creating}
          disabled={!newName.trim()}
        >
          Create
        </Button>
      </Group>

      {selected ? (
        <ChainEditor
          key={selected.id}
          chain={selected}
          templates={templates}
          currentStep={currentStep}
          onUpdateSteps={(steps) => updateSteps(selected.id, steps)}
          onStart={() => startChain(selected.id)}
          onDelete={() => deleteChain(selected.id)}
        />
      ) : (
        loaded && (
          <Text size="sm" c="dimmed">
            Create a chain to line up several runs, for example one per model or
            modulation bundle. They run one after another.
          </Text>
        )
      )}
    </Stack>
  );
}
