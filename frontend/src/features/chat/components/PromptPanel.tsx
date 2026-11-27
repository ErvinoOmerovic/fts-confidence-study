import { Card, Group, Stack, Text, Textarea, Title } from "@mantine/core";
import { IconFileText, IconTransform } from "@tabler/icons-react";

export function PromptPanel({
  title,
  badge,
  value,
  onChange,
  onSubmitShortcut,
}: {
  title: string;
  badge: string;
  value: string;
  onChange: (value: string) => void;
  onSubmitShortcut?: () => void;
}) {
  return (
    <Card h="100%" p="md">
      <Stack gap="sm">
        <Group justify="space-between" gap="sm">
          <Title order={4}>{title}</Title>
          <Group gap={5} wrap="nowrap">
            {badge === "Baseline" ? (
              <IconFileText size={14} stroke={1.7} color="var(--mantine-color-dimmed)" />
            ) : (
              <IconTransform
                size={14}
                stroke={1.7}
                color="var(--mantine-primary-color-light-color)"
              />
            )}
            <Text
              size="xs"
              fw={600}
              c={badge === "Baseline" ? "dimmed" : "var(--mantine-primary-color-light-color)"}
              style={{ whiteSpace: "nowrap" }}
            >
              {badge}
            </Text>
          </Group>
        </Group>
        <Textarea
          aria-label={title}
          minRows={5}
          autosize
          value={value}
          onChange={(event) => onChange(event.currentTarget.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) {
              event.preventDefault();
              onSubmitShortcut?.();
            }
          }}
        />
      </Stack>
    </Card>
  );
}
