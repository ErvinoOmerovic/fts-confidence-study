import { Stack, Text, Title } from "@mantine/core";

export function PageHeader({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <Stack gap={3} className="prism-page-intro">
      <Title order={1} style={{ fontSize: 32, letterSpacing: "-0.02em" }}>
        {title}
      </Title>
      {subtitle && <Text c="dimmed">{subtitle}</Text>}
    </Stack>
  );
}
