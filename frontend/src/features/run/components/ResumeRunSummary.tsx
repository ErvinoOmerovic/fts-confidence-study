import { Group, Progress, Stack, Text } from "@mantine/core";
import type { RecentRunOption } from "../../../lib/types";

export function ResumeRunSummary({ run }: { run: RecentRunOption }) {
  return (
    <Stack gap={6} mt="md">
      <Group justify="space-between">
        <Text size="sm">
          Run #{run.run_id}: {run.completed.toLocaleString()} completed
        </Text>
        <Text size="sm" fw={600}>
          next index {run.next_start.toLocaleString()}
        </Text>
      </Group>
      {run.benchmark_total !== null && (
        <Progress
          value={(run.next_start / run.benchmark_total) * 100}
          color="prism"
          radius="sm"
        />
      )}
      <Text size="xs" c="dimmed">
        Previous slice: {run.sample_start}
        {"-"}
        {run.sample_end ?? "end"}
        {run.benchmark_total !== null
          ? ` of ${run.benchmark_total.toLocaleString()} questions`
          : ""}
      </Text>
    </Stack>
  );
}
