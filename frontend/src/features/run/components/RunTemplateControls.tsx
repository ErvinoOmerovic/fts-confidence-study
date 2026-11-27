import { useState } from "react";
import {
  ActionIcon,
  Alert,
  Badge,
  Button,
  Group,
  Modal,
  Popover,
  Stack,
  Text,
  TextInput,
  Tooltip,
  UnstyledButton,
} from "@mantine/core";
import { IconChevronDown, IconDeviceFloppy, IconTemplate, IconTrash } from "@tabler/icons-react";
import { sameRunConfig } from "../../../lib/runTemplates";
import type { RunTemplate, RunTemplateConfig } from "../../../lib/types";
import { describeRange, describeSelection } from "../chain/chainSteps";

export function RunTemplateControls({
  config,
  canSave,
  templates,
  activeTemplate,
  onApply,
  onSave,
  onDelete,
}: {
  config: RunTemplateConfig;
  canSave: boolean;
  templates: RunTemplate[];
  activeTemplate: RunTemplate | null;
  onApply: (template: RunTemplate) => void;
  onSave: (name: string) => Promise<unknown>;
  onDelete: (templateId: number) => Promise<unknown>;
}) {
  const [listOpen, setListOpen] = useState(false);
  const [saveOpen, setSaveOpen] = useState(false);
  const [name, setName] = useState("");
  const [saving, setSaving] = useState(false);
  const [saveErr, setSaveErr] = useState<string | null>(null);
  const modified = activeTemplate !== null && !sameRunConfig(activeTemplate.config, config);

  function closeSave() {
    setSaveOpen(false);
    setName("");
    setSaveErr(null);
  }

  async function save() {
    setSaving(true);
    setSaveErr(null);
    try {
      await onSave(name.trim());
      closeSave();
    } catch (saveError) {
      setSaveErr(String(saveError));
    } finally {
      setSaving(false);
    }
  }

  return (
    <Group gap="xs">
      {activeTemplate && (
        <Tooltip
          label={modified ? "The selection was changed after loading this template." : "Loaded template"}
        >
          <Badge
            size="lg"
            radius="sm"
            variant="light"
            color={modified ? "gray" : "violet"}
            tt="none"
            leftSection={<IconTemplate size={14} />}
          >
            {activeTemplate.name}
            {modified && " · modified"}
          </Badge>
        </Tooltip>
      )}

      <Popover opened={listOpen} onChange={setListOpen} position="bottom-end" width={300} shadow="md">
        <Popover.Target>
          <Button
            size="xs"
            variant="default"
            rightSection={<IconChevronDown size={14} />}
            onClick={() => setListOpen((current) => !current)}
          >
            Templates
          </Button>
        </Popover.Target>
        <Popover.Dropdown p={6}>
          {templates.length === 0 ? (
            <Text size="xs" c="dimmed" p={6}>
              No templates yet. Save the current selection to reuse it later.
            </Text>
          ) : (
            <Stack gap={2}>
              {templates.map((template) => (
                <Group key={template.id} gap={4} wrap="nowrap">
                  <UnstyledButton
                    className="prism-template-option"
                    onClick={() => {
                      onApply(template);
                      setListOpen(false);
                    }}
                  >
                    <Text size="sm" fw={500} lineClamp={1}>{template.name}</Text>
                    <Text size="xs" c="dimmed" lineClamp={1}>
                      {describeSelection(template.config)} · {describeRange(template.config)}
                    </Text>
                  </UnstyledButton>
                  <Tooltip label="Delete template">
                    <ActionIcon
                      variant="subtle"
                      color="gray"
                      aria-label={`Delete template ${template.name}`}
                      onClick={() => void onDelete(template.id)}
                    >
                      <IconTrash size={14} />
                    </ActionIcon>
                  </Tooltip>
                </Group>
              ))}
            </Stack>
          )}
        </Popover.Dropdown>
      </Popover>

      <Button
        size="xs"
        variant="default"
        leftSection={<IconDeviceFloppy size={14} />}
        disabled={!canSave}
        onClick={() => setSaveOpen(true)}
      >
        Save as template
      </Button>

      <Modal opened={saveOpen} onClose={closeSave} title="Save run as template" centered>
        <Stack>
          {saveErr && <Alert color="red">{saveErr}</Alert>}
          <TextInput
            label="Name"
            placeholder="Tone study · gemma"
            value={name}
            onChange={(event) => setName(event.currentTarget.value)}
            data-autofocus
          />
          <Text size="xs" c="dimmed">
            Stores models, benchmarks, modulations, seeds, sample range and execution settings.
          </Text>
          <Group justify="flex-end">
            <Button variant="default" onClick={closeSave}>
              Cancel
            </Button>
            <Button onClick={save} loading={saving} disabled={!name.trim()}>
              Save template
            </Button>
          </Group>
        </Stack>
      </Modal>
    </Group>
  );
}
