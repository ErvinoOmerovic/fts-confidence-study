import { Group, Loader, SimpleGrid, Skeleton, Stack, Text } from "@mantine/core";

export function LoadingSkeleton() {
  return (
    <Stack gap="lg">
      <Group gap="xs">
        <Loader size="sm" />
        <Text size="sm" c="dimmed">Loading results…</Text>
      </Group>
      <Skeleton height={110} radius="md" />
      <SimpleGrid cols={{ base: 2, md: 4 }}>
        <Skeleton height={104} radius="md" />
        <Skeleton height={104} radius="md" />
        <Skeleton height={104} radius="md" />
        <Skeleton height={104} radius="md" />
      </SimpleGrid>
      <Skeleton height={360} radius="md" />
    </Stack>
  );
}
