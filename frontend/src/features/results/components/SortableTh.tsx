import { Group, Table, Text } from "@mantine/core";
import { IconChevronDown, IconChevronUp, IconSelector } from "@tabler/icons-react";

export function SortableTh({
  label,
  active,
  onClick,
  align,
}: {
  label: string;
  active?: "asc" | "desc";
  onClick: () => void;
  align?: "left" | "right";
}) {
  return (
    <Table.Th style={{ cursor: "pointer", userSelect: "none" }} onClick={onClick}>
      <Group
        gap={4}
        justify={align === "right" ? "flex-end" : "flex-start"}
        wrap="nowrap"
      >
        <Text className="prism-sortable-heading" size="xs" fw={700}>
          {label}
        </Text>
        {active === "asc" ? (
          <IconChevronUp size={14} />
        ) : active === "desc" ? (
          <IconChevronDown size={14} />
        ) : (
          <IconSelector size={14} opacity={0.3} />
        )}
      </Group>
    </Table.Th>
  );
}
