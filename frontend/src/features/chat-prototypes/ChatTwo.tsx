import { useState } from "react";
import {
  ActionIcon,
  Avatar,
  Badge,
  Box,
  Card,
  Group,
  Paper,
  SegmentedControl,
  SimpleGrid,
  Stack,
  Text,
  ThemeIcon,
  Tooltip,
} from "@mantine/core";
import { IconArrowUp, IconCopy, IconLanguage, IconSparkles } from "@tabler/icons-react";
import { PrototypeFrame } from "./PrototypeFrame";

const LANGUAGES = {
  en: {
    name: "English",
    code: "EN",
    prompt: "How can a city make summer heat safer for everyone?",
    answer:
      "Start with the hottest neighborhoods: add shade trees, cool roofs and drinking-water stations, then open air-conditioned public spaces during heat waves. Pair the changes with local alerts and check-ins for vulnerable residents.",
    clarity: 92,
    warmth: 73,
    directness: 88,
    observation: "Action-oriented and concise",
  },
  de: {
    name: "German",
    code: "DE",
    prompt: "Wie kann eine Stadt die Sommerhitze für alle sicherer machen?",
    answer:
      "Die Stadt sollte zuerst besonders heiße Viertel entlasten: mehr Schatten durch Bäume, helle Dächer und Trinkbrunnen. Bei Hitzewellen helfen kühle öffentliche Räume, lokale Warnungen und Besuche bei gefährdeten Menschen.",
    clarity: 90,
    warmth: 79,
    directness: 91,
    observation: "More communal and directive",
  },
  ja: {
    name: "Japanese",
    code: "JA",
    prompt: "都市は、夏の暑さからすべての人を守るために何ができますか？",
    answer:
      "まず暑さの厳しい地域を特定し、街路樹や日陰、給水所を増やします。猛暑日には涼しい公共施設を開放し、地域ごとの警報や、高齢者などへの見守りも組み合わせることが大切です。",
    clarity: 89,
    warmth: 86,
    directness: 76,
    observation: "More considerate and contextual",
  },
};

type LanguageKey = keyof typeof LANGUAGES;

export function ChatTwo() {
  const [language, setLanguage] = useState<LanguageKey>("en");
  const item = LANGUAGES[language];

  return (
    <PrototypeFrame
      eyebrow="Live language lens"
      title="Change one variable. Feel the answer shift."
      description="An immediate, audience-led demo: switch language and watch wording, tone, and response signals update together."
    >
      <SimpleGrid cols={{ base: 1, lg: 3 }} spacing="lg" className="language-layout">
        <Card className="language-chat" radius="xl" padding="xl">
          <Group justify="space-between" mb="xl">
            <Group gap="sm">
              <ThemeIcon variant="gradient" size={38} radius="xl"><IconSparkles size={19} /></ThemeIcon>
              <Box>
                <Text fw={750}>PRISM assistant</Text>
                <Text size="xs" c="dimmed">One model · three languages</Text>
              </Box>
            </Group>
            <Badge variant="dot" color="green">Live</Badge>
          </Group>

          <Stack gap="lg" className="language-messages">
            <Group justify="flex-end" align="flex-end" wrap="nowrap">
              <Paper className="message message-user" radius="lg" p="md">
                <Text>{item.prompt}</Text>
              </Paper>
              <Avatar size="sm" color="gray">YOU</Avatar>
            </Group>
            <Group align="flex-start" wrap="nowrap">
              <Avatar size="sm" color="prism"><IconSparkles size={15} /></Avatar>
              <Paper key={language} className="message message-assistant prototype-fade-in" radius="lg" p="md">
                <Group justify="space-between" mb="sm">
                  <Text size="xs" fw={800} c="prism">{item.code} RESPONSE</Text>
                  <Tooltip label="Copy response">
                    <ActionIcon variant="subtle" color="gray" size="sm"><IconCopy size={14} /></ActionIcon>
                  </Tooltip>
                </Group>
                <Text lh={1.65}>{item.answer}</Text>
              </Paper>
            </Group>
          </Stack>

          <Paper className="language-composer" radius="xl" mt="xl" p="xs">
            <Group justify="space-between" wrap="nowrap">
              <Text c="dimmed" size="sm" ml="sm" truncate>Ask the same thing another way…</Text>
              <ActionIcon radius="xl" size="lg"><IconArrowUp size={17} /></ActionIcon>
            </Group>
          </Paper>
        </Card>

        <Stack gap="lg" className="language-inspector">
          <Card radius="xl" padding="lg" className="language-picker-card">
            <Group gap="xs" mb="md">
              <IconLanguage size={17} />
              <Text fw={750}>Language</Text>
            </Group>
            <SegmentedControl
              fullWidth
              value={language}
              onChange={(value) => setLanguage(value as LanguageKey)}
              data={Object.entries(LANGUAGES).map(([value, languageItem]) => ({
                value,
                label: languageItem.code,
              }))}
            />
            <Text size="sm" c="dimmed" mt="md">
              Same intent, translated naturally into {item.name}.
            </Text>
          </Card>

          <Card radius="xl" padding="lg" className="language-signal-card">
            <Text size="xs" fw={800} c="dimmed" mb="lg">RESPONSE SIGNAL</Text>
            <Stack gap="lg">
              {[
                ["Clarity", item.clarity],
                ["Warmth", item.warmth],
                ["Directness", item.directness],
              ].map(([label, score]) => (
                <Box key={label as string}>
                  <Group justify="space-between" mb={6}>
                    <Text size="sm" fw={650}>{label}</Text>
                    <Text size="sm" ff="monospace">{score}</Text>
                  </Group>
                  <Box className="signal-track"><Box className="signal-fill" style={{ width: `${score}%` }} /></Box>
                </Box>
              ))}
            </Stack>
            <Paper p="md" radius="lg" mt="xl" className="language-observation">
              <Text size="xs" c="dimmed" mb={4}>OBSERVATION</Text>
              <Text fw={700}>{item.observation}</Text>
            </Paper>
          </Card>
        </Stack>
      </SimpleGrid>
    </PrototypeFrame>
  );
}
