import { useMemo, useState } from "react";
import {
  Badge,
  Box,
  Button,
  Card,
  Group,
  Paper,
  RingProgress,
  SimpleGrid,
  Slider,
  Stack,
  Text,
  Textarea,
  ThemeIcon,
} from "@mantine/core";
import { IconAdjustmentsHorizontal, IconRefresh, IconWand } from "@tabler/icons-react";
import { PrototypeFrame } from "./PrototypeFrame";

function describeLevel(value: number, low: string, high: string) {
  if (value < 34) return low;
  if (value > 66) return high;
  return "Balanced";
}

export function ChatThree() {
  const [clarity, setClarity] = useState(78);
  const [formality, setFormality] = useState(28);
  const [warmth, setWarmth] = useState(82);
  const [prompt, setPrompt] = useState("Tell a customer that their delivery will arrive two days late.");

  const generated = useMemo(() => {
    const greeting = warmth > 65 ? "Hi — I’m sorry to keep you waiting." : "Your delivery schedule has changed.";
    const explanation = clarity > 60
      ? "Your order will arrive two days later than planned because of a carrier delay."
      : "We’ve encountered an unforeseen fulfillment issue affecting the expected arrival window.";
    const ending = formality > 60
      ? "Please accept our apologies for the inconvenience caused."
      : warmth > 65
        ? "We know that’s frustrating, and we really appreciate your patience."
        : "Thank you for your patience.";
    return `${greeting} ${explanation} ${ending}`;
  }, [clarity, formality, warmth]);

  const fitScore = Math.round((clarity + warmth + (100 - Math.abs(formality - 40))) / 3);

  function reset() {
    setClarity(78);
    setFormality(28);
    setWarmth(82);
  }

  return (
    <PrototypeFrame
      eyebrow="Prompt modulation playground"
      title="Shape the voice. Watch the model move."
      description="A tactile whiteboard-style prototype where the audience controls communication qualities instead of editing prompt text."
    >
      <SimpleGrid cols={{ base: 1, lg: 12 }} spacing="lg" className="modulation-layout">
        <Card radius="xl" padding="xl" className="modulation-controls">
          <Group justify="space-between" mb="xl">
            <Group gap="sm">
              <ThemeIcon variant="light" radius="xl"><IconAdjustmentsHorizontal size={17} /></ThemeIcon>
              <Text fw={750}>Voice controls</Text>
            </Group>
            <Button variant="subtle" color="gray" size="xs" leftSection={<IconRefresh size={14} />} onClick={reset}>
              Reset
            </Button>
          </Group>

          <Stack gap={28}>
            <VoiceSlider
              label="Clarity"
              value={clarity}
              onChange={setClarity}
              left="Nuanced"
              right="Plain-spoken"
            />
            <VoiceSlider
              label="Formality"
              value={formality}
              onChange={setFormality}
              left="Conversational"
              right="Institutional"
            />
            <VoiceSlider
              label="Warmth"
              value={warmth}
              onChange={setWarmth}
              left="Detached"
              right="Empathetic"
            />
          </Stack>
        </Card>

        <Stack gap="lg" className="modulation-workbench">
          <Card radius="xl" padding="xl" className="modulation-input-card">
            <Group justify="space-between" mb="sm">
              <Text size="xs" fw={800} c="dimmed">CORE INTENT</Text>
              <Badge variant="light" color="gray">Editable</Badge>
            </Group>
            <Textarea
              value={prompt}
              onChange={(event) => setPrompt(event.currentTarget.value)}
              autosize
              minRows={2}
              maxRows={4}
              variant="unstyled"
              className="modulation-textarea"
            />
          </Card>

          <Card radius="xl" padding="xl" className="modulation-output-card">
            <Group justify="space-between" mb="xl">
              <Group gap="xs"><IconWand size={17} /><Text fw={750}>Live response</Text></Group>
              <Badge variant="dot" color="green">Refracted</Badge>
            </Group>
            <Text key={`${clarity}-${formality}-${warmth}`} className="modulation-answer prototype-fade-in">
              {generated}
            </Text>
            <SimpleGrid cols={{ base: 1, sm: 3 }} mt="xl" spacing="sm">
              <Paper p="md" radius="lg" className="voice-tag">
                <Text size="xs" c="dimmed">CLARITY</Text>
                <Text fw={750}>{describeLevel(clarity, "Nuanced", "Plain-spoken")}</Text>
              </Paper>
              <Paper p="md" radius="lg" className="voice-tag">
                <Text size="xs" c="dimmed">REGISTER</Text>
                <Text fw={750}>{describeLevel(formality, "Conversational", "Formal")}</Text>
              </Paper>
              <Paper p="md" radius="lg" className="voice-tag">
                <Text size="xs" c="dimmed">TONE</Text>
                <Text fw={750}>{describeLevel(warmth, "Detached", "Empathetic")}</Text>
              </Paper>
            </SimpleGrid>
          </Card>
        </Stack>

        <Card radius="xl" padding="lg" className="modulation-meter">
          <Stack align="center" justify="center" h="100%" gap="xs">
            <RingProgress
              size={138}
              thickness={10}
              roundCaps
              sections={[{ value: fitScore, color: "prism" }]}
              label={<Text ta="center" fw={850} fz={30}>{fitScore}</Text>}
            />
            <Text fw={750}>Audience fit</Text>
            <Text size="xs" c="dimmed" ta="center">Estimated for customer support</Text>
          </Stack>
        </Card>
      </SimpleGrid>
    </PrototypeFrame>
  );
}

interface VoiceSliderProps {
  label: string;
  value: number;
  onChange: (value: number) => void;
  left: string;
  right: string;
}

function VoiceSlider({ label, value, onChange, left, right }: VoiceSliderProps) {
  return (
    <Box>
      <Group justify="space-between" mb="xs">
        <Text fw={700}>{label}</Text>
        <Text size="sm" ff="monospace" c="prism">{value}</Text>
      </Group>
      <Slider value={value} onChange={onChange} label={null} aria-label={label} />
      <Group justify="space-between" mt={7}>
        <Text size="xs" c="dimmed">{left}</Text>
        <Text size="xs" c="dimmed">{right}</Text>
      </Group>
    </Box>
  );
}
