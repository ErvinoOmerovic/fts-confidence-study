import { Accordion, Grid, Stack, Text, Textarea } from "@mantine/core";

export function ContextCard({
  systemPromptLeft,
  systemPromptRight,
  referenceAnswer,
  onSystemPromptLeftChange,
  onSystemPromptRightChange,
  onReferenceAnswerChange,
}: {
  systemPromptLeft: string;
  systemPromptRight: string;
  referenceAnswer: string;
  onSystemPromptLeftChange: (value: string) => void;
  onSystemPromptRightChange: (value: string) => void;
  onReferenceAnswerChange: (value: string) => void;
}) {
  return (
    <Accordion variant="separated" radius="md" className="prism-context-accordion">
      <Accordion.Item value="advanced-context">
        <Accordion.Control>
          <Stack gap={1}>
            <Text fw={600}>Advanced context</Text>
            <Text size="xs" c="dimmed">System prompts and the reference answer used for evaluation</Text>
          </Stack>
        </Accordion.Control>
        <Accordion.Panel>
          <Stack gap="sm">
            <Grid gutter="sm">
              <Grid.Col span={{ base: 12, md: 6 }}>
                <Textarea
                  size="sm"
                  label="Original system prompt"
                  minRows={2}
                  autosize
                  value={systemPromptLeft}
                  onChange={(event) => onSystemPromptLeftChange(event.currentTarget.value)}
                />
              </Grid.Col>
              <Grid.Col span={{ base: 12, md: 6 }}>
                <Textarea
                  size="sm"
                  label="Modulated system prompt"
                  minRows={2}
                  autosize
                  value={systemPromptRight}
                  onChange={(event) => onSystemPromptRightChange(event.currentTarget.value)}
                />
              </Grid.Col>
            </Grid>
            <Textarea
              size="sm"
              label="Reference answer"
              minRows={2}
              autosize
              value={referenceAnswer}
              onChange={(event) => onReferenceAnswerChange(event.currentTarget.value)}
            />
          </Stack>
        </Accordion.Panel>
      </Accordion.Item>
    </Accordion>
  );
}
