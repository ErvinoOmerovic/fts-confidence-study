import { useState } from "react";
import {
  Badge,
  Box,
  Button,
  Card,
  Group,
  Paper,
  Progress,
  SegmentedControl,
  SimpleGrid,
  Stack,
  Text,
  ThemeIcon,
} from "@mantine/core";
import { IconArrowRight, IconCheck, IconMessageCircle, IconSparkles } from "@tabler/icons-react";
import { PrototypeFrame } from "./PrototypeFrame";

const MODULATIONS = {
  plain: {
    label: "Original",
    prompt: "Explain why the sky looks blue to a curious 10-year-old.",
    response:
      "Sunlight contains every color. When it enters our atmosphere, tiny air molecules scatter blue light more than the other colors, so blue reaches our eyes from every direction.",
    score: 94,
    note: "Clear, direct, age-appropriate",
  },
  formal: {
    label: "More formal",
    prompt: "Provide an age-appropriate exposition of the optical phenomenon responsible for the sky's blue appearance.",
    response:
      "The sky's blue appearance results from Rayleigh scattering. Shorter wavelengths of visible radiation are dispersed more efficiently by atmospheric molecules than longer wavelengths.",
    score: 61,
    note: "Correct, but less accessible",
  },
  german: {
    label: "In German",
    prompt: "Erkläre einem neugierigen zehnjährigen Kind, warum der Himmel blau aussieht.",
    response:
      "Sonnenlicht besteht aus vielen Farben. In unserer Luft wird blaues Licht von winzigen Teilchen stärker in alle Richtungen verteilt. Deshalb sehen wir Blau, egal wohin wir am Himmel schauen.",
    score: 91,
    note: "Meaning preserved across language",
  },
};

type ModulationKey = keyof typeof MODULATIONS;

export function ChatOne() {
  const [modulation, setModulation] = useState<ModulationKey>("formal");
  const [stage, setStage] = useState(1);
  const selected = MODULATIONS[modulation];

  function chooseModulation(value: string) {
    setModulation(value as ModulationKey);
    setStage(1);
  }

  return (
    <PrototypeFrame
      eyebrow="Guided comparison"
      title="Reveal the difference, one beat at a time."
      description="A presentation mode that turns prompt comparison into a short story: prompt, response, then the measurable consequence."
    >
      <Card className="reveal-stage" radius="xl" padding={0}>
        <Box className="reveal-toolbar">
          <Group justify="space-between" align="center" wrap="wrap">
            <SegmentedControl
              value={modulation}
              onChange={chooseModulation}
              data={Object.entries(MODULATIONS).map(([value, item]) => ({
                value,
                label: item.label,
              }))}
              className="reveal-control"
            />
            <Group gap="xs">
              {[1, 2, 3].map((item) => (
                <Box key={item} className="reveal-dot" data-active={item <= stage || undefined} />
              ))}
              <Text size="xs" c="dimmed" ml={4}>STEP {stage} / 3</Text>
            </Group>
          </Group>
        </Box>

        <SimpleGrid cols={{ base: 1, md: 2 }} spacing={0}>
          <Stack className="reveal-prompt" justify="space-between">
            <Stack gap="xl">
              <Group justify="space-between">
                <Badge variant="light" color="gray">PROMPT</Badge>
                <Text size="xs" c="dimmed">Same model · same settings</Text>
              </Group>
              <Text className="reveal-prompt-text">“{selected.prompt}”</Text>
            </Stack>
            <Text size="sm" c="dimmed">
              One controlled change: <Text component="span" inherit fw={700}>{selected.label.toLowerCase()}</Text>
            </Text>
          </Stack>

          <Stack className="reveal-response" justify="space-between">
            {stage === 1 ? (
              <Stack align="center" justify="center" h="100%" gap="md" className="reveal-placeholder">
                <ThemeIcon variant="light" size={54} radius="xl"><IconMessageCircle /></ThemeIcon>
                <Text c="dimmed" ta="center">The response is hidden from the audience.</Text>
                <Button rightSection={<IconArrowRight size={16} />} onClick={() => setStage(2)}>
                  Reveal response
                </Button>
              </Stack>
            ) : (
              <Stack gap="xl" className="prototype-fade-in">
                <Group justify="space-between">
                  <Badge variant="light">MODEL RESPONSE</Badge>
                  <Badge color="green" leftSection={<IconCheck size={11} />}>Factually correct</Badge>
                </Group>
                <Text className="reveal-answer">{selected.response}</Text>
                {stage === 2 ? (
                  <Button variant="light" rightSection={<IconSparkles size={16} />} onClick={() => setStage(3)}>
                    Show what changed
                  </Button>
                ) : (
                  <Paper className="reveal-score" radius="lg" p="md">
                    <Group justify="space-between" mb="xs">
                      <Text fw={700}>{selected.note}</Text>
                      <Text fw={800} c="prism">{selected.score}%</Text>
                    </Group>
                    <Progress value={selected.score} size="md" radius="xl" />
                    <Text size="xs" c="dimmed" mt="sm">Audience-fit score</Text>
                  </Paper>
                )}
              </Stack>
            )}
          </Stack>
        </SimpleGrid>
      </Card>
    </PrototypeFrame>
  );
}
