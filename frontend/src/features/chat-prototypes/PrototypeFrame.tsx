import { Anchor, Box, Container, Group, Stack, Text } from "@mantine/core";
import { IconArrowLeft, IconPrism } from "@tabler/icons-react";
import { Link, useLocation } from "react-router-dom";
import type { ReactNode } from "react";
import "./chatPrototypes.css";

const PROTOTYPES = [
  { path: "/chat1", label: "01 · Reveal" },
  { path: "/chat2", label: "02 · Language" },
  { path: "/chat3", label: "03 · Modulate" },
];

interface PrototypeFrameProps {
  eyebrow: string;
  title: string;
  description: string;
  children: ReactNode;
}

export function PrototypeFrame({ eyebrow, title, description, children }: PrototypeFrameProps) {
  const location = useLocation();

  return (
    <Box className="prototype-shell">
      <Container size="xl" py={{ base: "md", md: 32 }}>
        <Stack gap={28}>
          <Group justify="space-between" align="center" wrap="wrap" gap="md">
            <Anchor component={Link} to="/chat" c="dimmed" underline="never" size="sm">
              <Group gap={7}>
                <IconArrowLeft size={15} />
                Research chat
              </Group>
            </Anchor>
            <Group className="prototype-switcher" gap={4}>
              {PROTOTYPES.map((prototype) => (
                <Anchor
                  key={prototype.path}
                  component={Link}
                  to={prototype.path}
                  className="prototype-switcher-link"
                  data-active={location.pathname === prototype.path || undefined}
                  underline="never"
                >
                  {prototype.label}
                </Anchor>
              ))}
            </Group>
          </Group>

          <Stack gap={8} className="prototype-heading">
            <Group gap={8}>
              <IconPrism size={15} />
              <Text className="prototype-eyebrow">{eyebrow}</Text>
            </Group>
            <Text component="h1" className="prototype-title">
              {title}
            </Text>
            <Text c="dimmed" maw={650} size="lg">
              {description}
            </Text>
          </Stack>

          {children}
        </Stack>
      </Container>
    </Box>
  );
}
