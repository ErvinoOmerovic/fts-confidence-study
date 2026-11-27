import { Box, Card, Stack, Text, ThemeIcon } from "@mantine/core";
import type { Icon } from "@tabler/icons-react";
import type { ReactNode } from "react";

interface EmptyStateProps {
  icon: Icon;
  title: string;
  body?: string;
  color?: string;
  action?: ReactNode;
}

export function EmptyState({ icon: IconEl, title, body, color = "gray", action }: EmptyStateProps) {
  return (
    <Card py={36} style={{ borderStyle: "dashed" }}>
      <Stack align="center" gap="xs">
        <ThemeIcon variant="light" color={color} size={52} radius="xl">
          <IconEl size={28} stroke={1.4} />
        </ThemeIcon>
        <Text fw={600} size="md">
          {title}
        </Text>
        {body && (
          <Text size="sm" c="dimmed" ta="center" maw={440}>
            {body}
          </Text>
        )}
        {action && <Box mt="xs">{action}</Box>}
      </Stack>
    </Card>
  );
}
