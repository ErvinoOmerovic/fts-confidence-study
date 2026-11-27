import { useState, type ReactNode } from "react";
import {
  ActionIcon,
  Checkbox,
  Collapse,
  Group,
  Pill,
  PillsInput,
  Popover,
  Radio,
  ScrollArea,
  Stack,
  Text,
  UnstyledButton,
} from "@mantine/core";
import { IconChevronDown, IconChevronRight } from "@tabler/icons-react";
import {
  bundleLabel,
  selectedBundles,
  toggleBundle,
  type ModulationGroup,
} from "../lib/modulationGroups";

interface BaseProps {
  label: string;
  description?: string;
  groups: ModulationGroup[];
  size?: "xs" | "sm" | "md";
  /** Shown in the dropdown when there is nothing to choose from. */
  nothingFound?: string;
}

/**
 * - `bundles`: several modulations; a whole category can be selected at once.
 * - `ordered`: several modulations whose order matters, so they stay individual.
 * - `single`: exactly one modulation.
 */
type ModeProps =
  | { mode: "bundles" | "ordered"; value: string[]; onChange: (value: string[]) => void }
  | { mode: "single"; value: string | null; onChange: (value: string | null) => void };

export function ModulationGroupSelect(props: BaseProps & ModeProps) {
  const { label, description, groups, size, nothingFound = "No modulations available." } = props;
  const [opened, setOpened] = useState(false);
  const [expanded, setExpanded] = useState<string[]>([]);
  const selected =
    props.mode === "single" ? (props.value ? [props.value] : []) : props.value;

  function setSelected(next: string[]) {
    if (props.mode === "single") props.onChange(next[0] ?? null);
    else props.onChange(next);
  }

  function setOpenedWithSelection(next: boolean) {
    if (next) {
      // Reveal the categories that already hold a selection.
      const withSelection = groups
        .filter((group) => group.items.some((item) => selected.includes(item)))
        .map((group) => group.group);
      setExpanded((current) => [...new Set([...current, ...withSelection])]);
    }
    setOpened(next);
  }

  function toggleExpanded(group: string) {
    setExpanded((current) =>
      current.includes(group)
        ? current.filter((item) => item !== group)
        : [...current, group]
    );
  }

  function chooseItem(item: string) {
    if (props.mode === "single") {
      setSelected([item]);
      setOpened(false);
      return;
    }
    setSelected(
      selected.includes(item)
        ? selected.filter((current) => current !== item)
        : [...selected, item]
    );
  }

  function renderPills(): ReactNode {
    if (props.mode === "single") {
      return selected.map((item) => <Pill key={item}>{item}</Pill>);
    }
    if (props.mode === "ordered") {
      return selected.map((item) => (
        <Pill key={item} withRemoveButton onRemove={() => chooseItem(item)}>
          {item}
        </Pill>
      ));
    }
    return selectedBundles(groups, selected).map((bundle) => (
      <Pill
        key={bundle.group}
        withRemoveButton
        onRemove={() => setSelected(selected.filter((item) => !bundle.items.includes(item)))}
      >
        {bundleLabel(bundle)}
      </Pill>
    ));
  }

  return (
    <Popover
      opened={opened}
      onChange={setOpenedWithSelection}
      width="target"
      position="bottom-start"
      shadow="md"
    >
      <Popover.Target>
        <PillsInput
          size={size}
          label={label}
          description={description}
          pointer
          rightSection={<IconChevronDown size={16} />}
          rightSectionPointerEvents="none"
          onClick={() => setOpenedWithSelection(!opened)}
        >
          <Pill.Group>
            {renderPills()}
            <PillsInput.Field
              readOnly
              pointer
              aria-label={label}
              style={{ minWidth: 0, flex: "0 0 1px" }}
              onKeyDown={(event) => {
                if (event.key !== "Enter" && event.key !== " ") return;
                event.preventDefault();
                setOpenedWithSelection(!opened);
              }}
            />
          </Pill.Group>
        </PillsInput>
      </Popover.Target>
      <Popover.Dropdown p="xs">
        <ScrollArea.Autosize mah={320} type="auto">
          <Stack gap={6}>
            {groups.length === 0 && (
              <Text size="xs" c="dimmed" px={4} py={2}>{nothingFound}</Text>
            )}
            {groups.map((group) => {
              const count = group.items.filter((item) => selected.includes(item)).length;
              const isExpanded = expanded.includes(group.group);
              const groupLabel = `${group.group} (${count}/${group.items.length})`;
              return (
                <div key={group.group}>
                  <Group gap={4} wrap="nowrap">
                    <ActionIcon
                      variant="subtle"
                      color="gray"
                      size="sm"
                      aria-label={`${isExpanded ? "Collapse" : "Expand"} ${group.group}`}
                      aria-expanded={isExpanded}
                      onClick={() => toggleExpanded(group.group)}
                    >
                      {isExpanded ? <IconChevronDown size={14} /> : <IconChevronRight size={14} />}
                    </ActionIcon>
                    {props.mode === "bundles" ? (
                      <Checkbox
                        size="xs"
                        label={groupLabel}
                        checked={count === group.items.length}
                        indeterminate={count > 0 && count < group.items.length}
                        onChange={() => setSelected(toggleBundle(group, selected))}
                      />
                    ) : (
                      <UnstyledButton onClick={() => toggleExpanded(group.group)}>
                        <Text size="xs" fw={count > 0 ? 600 : 400}>{groupLabel}</Text>
                      </UnstyledButton>
                    )}
                  </Group>
                  <Collapse in={isExpanded}>
                    <Stack gap={6} pl={32} pt={6}>
                      {group.items.map((item) =>
                        props.mode === "single" ? (
                          <Radio
                            key={item}
                            size="xs"
                            label={item}
                            checked={selected.includes(item)}
                            onChange={() => chooseItem(item)}
                          />
                        ) : (
                          <Checkbox
                            key={item}
                            size="xs"
                            label={item}
                            checked={selected.includes(item)}
                            onChange={() => chooseItem(item)}
                          />
                        )
                      )}
                    </Stack>
                  </Collapse>
                </div>
              );
            })}
          </Stack>
        </ScrollArea.Autosize>
      </Popover.Dropdown>
    </Popover>
  );
}
