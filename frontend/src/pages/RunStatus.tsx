import { Container, Stack } from "@mantine/core";
import { PageHeader } from "../components/PageHeader";
import { RunStatusPanel } from "../features/run/status/RunStatusPanel";

export function RunStatus() {
  return (
    <Container size="xl" py="lg">
      <Stack gap="lg">
        <PageHeader
          title="Run status"
          subtitle="Monitor active, queued, and recently completed evaluations."
        />
        <RunStatusPanel />
      </Stack>
    </Container>
  );
}