import {
  AppShell,
  Box,
  Group,
  Text,
  ActionIcon,
  Menu,
  ThemeIcon,
  Tooltip,
  useMantineColorScheme,
  useComputedColorScheme,
} from "@mantine/core";
import {
  IconBook2,
  IconChartBar,
  IconMenu2,
  IconSparkles,
  IconSun,
  IconMoon,
  IconPlayerPlay,
  IconPrism,
  IconRefresh,
  IconSearch,
} from "@tabler/icons-react";
import { NavLink as RouterNavLink, useLocation } from "react-router-dom";
import { RunStatusIndicator } from "../features/run/status/RunStatusIndicator";
import { RunStatusProvider } from "../features/run/status/RunStatusContext";
import { refreshEvaluationData } from "../lib/evaluationCache";

const NAV_ITEMS = [
  { path: "/results", label: "Results", icon: IconChartBar },
  { path: "/analysis", label: "Analysis", icon: IconSearch },
  { path: "/chat", label: "Chat", icon: IconSparkles },
  { path: "/run", label: "Run", icon: IconPlayerPlay },
  { path: "/benchmarks", label: "Benchmarks", icon: IconBook2 },
];

export function Layout({ children }: { children: React.ReactNode }) {
  const location = useLocation();
  const { setColorScheme } = useMantineColorScheme();
  const computed = useComputedColorScheme("light", { getInitialValueInEffect: true });

  return (
    <RunStatusProvider>
      <AppShell
        header={{ height: 64 }}
        padding="md"
        classNames={{ header: "prism-app-header", main: "prism-app-main" }}
      >
      <AppShell.Header>
        <Group h="100%" px="lg" justify="space-between">
          <Box
            component={RouterNavLink}
            to="/results"
            className="prism-brand"
            aria-label="PRISM results"
          >
            <Group gap="sm" align="center">
              <ThemeIcon
                variant="gradient"
                size={36}
                radius="md"
                className="prism-brand-mark"
              >
                <IconPrism size={21} stroke={1.8} />
              </ThemeIcon>
              <Box>
                <Text
                  fw={700}
                  size="lg"
                  style={{ letterSpacing: "0.04em", lineHeight: 1 }}
                >
                  PRISM
                </Text>
                <Text size="10px" c="dimmed" mt={3} style={{ lineHeight: 1 }} visibleFrom="xs">
                  ROBUSTNESS LAB
                </Text>
              </Box>
            </Group>
          </Box>

          <Group
            component="nav"
            aria-label="Primary navigation"
            gap={0}
            h="100%"
            visibleFrom="sm"
            className="prism-primary-nav"
          >
            {NAV_ITEMS.map((item) => {
              const active = location.pathname === item.path;
              return (
                <Box
                  key={item.path}
                  component={RouterNavLink}
                  to={item.path}
                  className="prism-primary-nav-link"
                  data-active={active || undefined}
                  aria-current={active ? "page" : undefined}
                >
                  <item.icon className="prism-primary-nav-icon" size={17} stroke={1.8} />
                  <Text component="span" size="sm" fw={active ? 700 : 600}>
                    {item.label}
                  </Text>
                </Box>
              );
            })}
          </Group>

          <Group gap="xs">
            <Menu position="bottom-end" shadow="md" width={180}>
              <Menu.Target>
                <ActionIcon variant="default" size="lg" hiddenFrom="sm" aria-label="Open navigation">
                  <IconMenu2 size={18} />
                </ActionIcon>
              </Menu.Target>
              <Menu.Dropdown>
                {NAV_ITEMS.map((item) => (
                  <Menu.Item
                    key={item.path}
                    component={RouterNavLink}
                    to={item.path}
                    leftSection={<item.icon size={16} />}
                    color={location.pathname === item.path ? "prism" : undefined}
                    aria-current={location.pathname === item.path ? "page" : undefined}
                  >
                    {item.label}
                  </Menu.Item>
                ))}
              </Menu.Dropdown>
            </Menu>
            <RunStatusIndicator />
            <Tooltip label="Reload data from database">
              <ActionIcon
                variant="default"
                size="lg"
                onClick={refreshEvaluationData}
                aria-label="Reload data from database"
              >
                <IconRefresh size={18} />
              </ActionIcon>
            </Tooltip>
            <Tooltip label={computed === "light" ? "Use dark mode" : "Use light mode"}>
              <ActionIcon
                variant="default"
                size="lg"
                onClick={() => setColorScheme(computed === "light" ? "dark" : "light")}
                aria-label={computed === "light" ? "Use dark mode" : "Use light mode"}
              >
                {computed === "light" ? <IconMoon size={18} /> : <IconSun size={18} />}
              </ActionIcon>
            </Tooltip>
          </Group>
        </Group>
      </AppShell.Header>

        <AppShell.Main>{children}</AppShell.Main>
      </AppShell>
    </RunStatusProvider>
  );
}
