import {
  Alert,
  Badge,
  Button,
  Code,
  Divider,
  Group,
  Modal,
  ScrollArea,
  SimpleGrid,
  Skeleton,
  Stack,
  Text,
} from "@mantine/core";
import { IconBug } from "@tabler/icons-react";
import { useState } from "react";
import { API } from "../../../lib/api";
import { postJson } from "../../../lib/http";
import { variantLabel } from "../../../lib/seeds";
import type { DiagnosticPreview } from "../../../lib/types";

export function DiagnosticPreviewButton({
  enabled,
  provider,
  model,
  benchmark,
  modulation,
  seed,
  sampleIndex,
}: {
  enabled: boolean;
  provider: string;
  model: string;
  benchmark: string;
  modulation: string;
  seed: number | undefined;
  sampleIndex: number;
}) {
  const [opened, setOpened] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [preview, setPreview] = useState<DiagnosticPreview | null>(null);
  const complete = Boolean(provider && model && benchmark && modulation && seed !== undefined);

  async function inspect() {
    setOpened(true);
    setLoading(true);
    setError(null);
    setPreview(null);
    try {
      setPreview(
        await postJson<DiagnosticPreview>(
          API.diagnosticPreview,
          { provider, model, benchmark, modulation, seed, sample_index: sampleIndex },
          "Request preview could not be loaded"
        )
      );
    } catch (requestError) {
      setError(String(requestError));
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <Button
        variant="default"
        size="sm"
        leftSection={<IconBug size={17} />}
        disabled={!enabled || !complete}
        loading={loading}
        onClick={() => void inspect()}
      >
        Inspect sample
      </Button>
      <Modal
        opened={opened}
        onClose={() => setOpened(false)}
        title={`Resolved request · sample ${sampleIndex}`}
        size="xl"
      >
        {error && <Alert color="red">{error}</Alert>}
        {loading && (
          <Stack gap="md" py="md" aria-label="Loading resolved request">
            <Skeleton height={24} width="55%" />
            <Skeleton height={80} />
            <Skeleton height={140} />
          </Stack>
        )}
        {preview && (
          <ScrollArea.Autosize mah="75vh">
            <Stack gap="md">
              <Group gap="xs">
                <Badge>{preview.provider}</Badge>
                <Badge variant="light">{preview.provider_type}</Badge>
                <Badge variant="light" color="gray">
                  {preview.model} → {preview.resolved_model}
                </Badge>
                <Badge variant="light" color="violet">
                  {variantLabel(preview.benchmark, preview.modulation, preview.seed)}
                </Badge>
              </Group>
              <Text size="xs" c="dimmed">
                Endpoint: {preview.provider_base_url || "provider default"} · benchmark size{" "}
                {preview.benchmark_size.toLocaleString()}
              </Text>
              {preview.messages.map((message) => (
                <Stack key={message.role} gap={4}>
                  <Text size="xs" fw={700} tt="uppercase">{message.role}</Text>
                  <Code block style={{ whiteSpace: "pre-wrap" }}>
                    {message.content || "(empty)"}
                  </Code>
                </Stack>
              ))}
              <Divider />
              <SimpleGrid cols={{ base: 1, sm: 2 }}>
                <Meta label="Comparison" value={preview.comparison_type} />
                <Meta label="Answer extraction" value={preview.answer_extraction} />
              </SimpleGrid>
              <Stack gap={4}>
                <Text size="xs" fw={700} tt="uppercase">Reference answer</Text>
                <Code block style={{ whiteSpace: "pre-wrap" }}>{preview.reference_answer}</Code>
              </Stack>
              <SimpleGrid cols={{ base: 1, md: 2 }}>
                <JsonBlock label="Sanitized request options" value={preview.request_options} />
                <JsonBlock label="Judge configuration" value={preview.judge} />
              </SimpleGrid>
            </Stack>
          </ScrollArea.Autosize>
        )}
      </Modal>
    </>
  );
}

function Meta({ label, value }: { label: string; value: string }) {
  return (
    <Stack gap={2}>
      <Text size="xs" c="dimmed">{label}</Text>
      <Text size="sm" fw={600}>{value}</Text>
    </Stack>
  );
}

function JsonBlock({ label, value }: { label: string; value: Record<string, unknown> }) {
  return (
    <Stack gap={4}>
      <Text size="xs" fw={700} tt="uppercase">{label}</Text>
      <Code block style={{ whiteSpace: "pre-wrap" }}>{JSON.stringify(value, null, 2)}</Code>
    </Stack>
  );
}
