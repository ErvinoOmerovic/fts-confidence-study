import {
  Alert,
  Box,
  Card,
  Divider,
  Group,
  ScrollArea,
  Stack,
  Text,
  Title,
} from "@mantine/core";
import { IconCheck, IconPlayerPlay, IconX } from "@tabler/icons-react";
import { useLayoutEffect, useRef } from "react";
import type { ChatSideState } from "../../../lib/chatStream";
import { formatNumber, statusColor } from "../format";
import { MarkdownContent } from "./MarkdownContent";

export function AnswerPanel({
  title,
  modelLabel,
  side,
  correct,
}: {
  title: string;
  modelLabel: string;
  side: ChatSideState;
  correct: boolean | null;
}) {
  return (
    <Card h="100%" p="md">
      <Stack gap="sm">
        <Group justify="space-between" align="center">
          <Stack gap={2}>
            <Title order={4}>{title}</Title>
            <Text size="xs" c="dimmed">
              {modelLabel}
            </Text>
          </Stack>
          <Group gap="xs">
            <StateMeta label={side.status} color={statusColor(side.status)} />
            <CorrectnessMeta correct={correct} />
          </Group>
        </Group>
        {side.error && <Alert color="red">{side.error}</Alert>}
        <Box
          p="sm"
          style={{
            border: "1px solid var(--mantine-color-default-border)",
            borderRadius: 8,
            background: "var(--mantine-color-default-hover)",
            color: "var(--mantine-color-text)",
          }}
        >
          <Stack gap="xs">
            <Group justify="space-between">
              <Text size="sm" fw={600}>
                Reasoning
              </Text>
              {side.output?.reasoning_tokens !== null &&
              side.output?.reasoning_tokens !== undefined ? (
                <InlineMetric value={`${side.output.reasoning_tokens.toLocaleString()} tokens`} />
              ) : side.reasoning && side.status === "streaming" ? (
                <StateMeta label="streaming" color="blue" />
              ) : null}
            </Group>
            <AutoScrollArea content={side.reasoning} height={120}>
              <MarkdownContent
                content={side.reasoning || "No streamed reasoning from this provider."}
                dimmed
              />
            </AutoScrollArea>
          </Stack>
        </Box>
        <Divider label="Answer" labelPosition="left" />
        <Box
          p="sm"
          style={{
            border: "1px solid var(--mantine-color-default-border)",
            borderRadius: 8,
            background: "var(--mantine-color-body)",
            color: "var(--mantine-color-text)",
            minHeight: 260,
          }}
        >
          <AutoScrollArea content={side.text} height={230}>
            <MarkdownContent content={side.text || "The answer will stream here."} />
          </AutoScrollArea>
        </Box>
        <Group gap="xs">
          <Metric
            label="Time"
            value={side.output?.time ? `${side.output.time.toFixed(2)}s` : null}
          />
          <Metric label="Prompt" value={formatNumber(side.output?.prompt_tokens)} />
          <Metric label="Completion" value={formatNumber(side.output?.completion_tokens)} />
          <Metric label="Total" value={formatNumber(side.output?.total_tokens)} />
        </Group>
      </Stack>
    </Card>
  );
}

function AutoScrollArea({
  children,
  content,
  height,
}: {
  children: React.ReactNode;
  content: string;
  height: number;
}) {
  const viewportRef = useRef<HTMLDivElement>(null);
  // Only follow the stream while the user is at (or near) the bottom,
  // so scrolling up to reread isn't fought by the autoscroll.
  const pinnedRef = useRef(true);

  useLayoutEffect(() => {
    const viewport = viewportRef.current;
    if (viewport && pinnedRef.current) viewport.scrollTop = viewport.scrollHeight;
  }, [content]);

  return (
    <ScrollArea
      h={height}
      type="auto"
      viewportRef={viewportRef}
      onScrollPositionChange={() => {
        const viewport = viewportRef.current;
        if (!viewport) return;
        pinnedRef.current =
          viewport.scrollHeight - viewport.scrollTop - viewport.clientHeight < 40;
      }}
    >
      {children}
    </ScrollArea>
  );
}

function CorrectnessMeta({ correct }: { correct: boolean | null }) {
  if (correct === null) return <StateMeta label="ungraded" color="gray" />;
  return (
    <Group
      gap={5}
      wrap="nowrap"
      className="prism-answer-meta"
      c={correct ? "teal" : "red"}
    >
      {correct ? (
        <IconCheck size={14} stroke={1.8} aria-hidden />
      ) : (
        <IconX size={14} stroke={1.8} aria-hidden />
      )}
      <Text size="xs" fw={600} style={{ whiteSpace: "nowrap" }}>
        {correct ? "Correct" : "Incorrect"}
      </Text>
    </Group>
  );
}

function Metric({ label, value }: { label: string; value: string | null }) {
  if (!value) return null;
  return <InlineMetric value={`${label}: ${value}`} />;
}

function StateMeta({ label, color }: { label: string; color: "blue" | "teal" | "red" | "gray" }) {
  return (
    <Group gap={5} wrap="nowrap" className="prism-answer-meta" c={color}>
      <IconPlayerPlay size={14} stroke={1.8} aria-hidden />
      <Text size="xs" fw={600} style={{ whiteSpace: "nowrap" }}>
        {label}
      </Text>
    </Group>
  );
}

function InlineMetric({ value }: { value: string }) {
  return (
    <Text size="xs" c="dimmed" fw={600} style={{ whiteSpace: "nowrap" }}>
      {value}
    </Text>
  );
}
