import { Fragment } from "react";
import {
  ActionIcon,
  Card,
  Group,
  ScrollArea,
  Table,
  Tabs,
  Text,
  Title,
  Tooltip,
} from "@mantine/core";
import {
  IconCode,
  IconEdit,
  IconListDetails,
  IconStack2,
} from "@tabler/icons-react";
import { isPlainModulation, variantSeeds } from "../../../lib/seeds";
import type { ModulationDefinitionOption, SeedsByVariant } from "../../../lib/types";
import { categoryLabel } from "../../../lib/modulationGroups";

export function ModulationLibrary({
  benchmarks,
  seeds,
  definitions,
  onEditDefinition,
}: {
  benchmarks: Record<string, string[]>;
  seeds: SeedsByVariant | undefined;
  definitions: ModulationDefinitionOption[];
  onEditDefinition: (definition: ModulationDefinitionOption) => void;
}) {
  const variantCount = Object.values(benchmarks).reduce(
    (count, variants) => count + variants.length,
    0
  );

  return (
    <Card p="md">
      <Group justify="space-between" mb="sm">
        <Title order={4}>Modulation library</Title>
        <Text size="xs" c="dimmed">Definitions and generated variants</Text>
      </Group>

      <Tabs defaultValue="definitions" variant="outline">
        <Tabs.List>
          <Tabs.Tab
            value="definitions"
            leftSection={<IconListDetails size={15} />}
            rightSection={<Text size="xs" c="dimmed">{definitions.length}</Text>}
          >
            Definitions
          </Tabs.Tab>
          <Tabs.Tab
            value="variants"
            leftSection={<IconStack2 size={15} />}
            rightSection={<Text size="xs" c="dimmed">{variantCount}</Text>}
          >
            Variants
          </Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="definitions" pt="xs">
          <ScrollArea.Autosize mah={280}>
            <Table verticalSpacing="xs" horizontalSpacing="sm" highlightOnHover>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Name</Table.Th>
                  <Table.Th>Category</Table.Th>
                  <Table.Th>Type</Table.Th>
                  <Table.Th>Prompt instruction</Table.Th>
                  <Table.Th w={42} />
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {definitions.map((definition) => (
                  <Table.Tr key={definition.name}>
                    <Table.Td>
                      <Text size="sm" fw={600}>{definition.name}</Text>
                    </Table.Td>
                    <Table.Td>
                      <Text size="xs" c="dimmed">
                        {categoryLabel(definition.category)}
                      </Text>
                    </Table.Td>
                    <Table.Td>
                      <Group gap={6} wrap="nowrap">
                        <IconCode
                          size={14}
                          stroke={1.8}
                          color="var(--mantine-color-dimmed)"
                          aria-hidden
                        />
                        <Text size="xs" fw={600} c="dimmed">
                          {definition.custom ? "System text" : "Code"}
                        </Text>
                      </Group>
                    </Table.Td>
                    <Table.Td maw={520}>
                      <Text size="xs" c="dimmed" lineClamp={2}>
                        {definition.system_text || "Defined in code"}
                      </Text>
                    </Table.Td>
                    <Table.Td>
                      {definition.custom && (
                        <Tooltip label={`Edit ${definition.name}`}>
                          <ActionIcon
                            variant="subtle"
                            aria-label={`Edit ${definition.name}`}
                            onClick={() => onEditDefinition(definition)}
                          >
                            <IconEdit size={16} />
                          </ActionIcon>
                        </Tooltip>
                      )}
                    </Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </ScrollArea.Autosize>
        </Tabs.Panel>

        <Tabs.Panel value="variants" pt="xs">
          <ScrollArea.Autosize mah={280}>
            <Table verticalSpacing="xs" horizontalSpacing="sm" highlightOnHover>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th w={150}>Benchmark</Table.Th>
                  <Table.Th>Variants</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {Object.entries(benchmarks).map(([benchmark, variants]) => (
                  <Table.Tr key={benchmark}>
                    <Table.Td>
                      <Text size="sm" fw={600}>{benchmark}</Text>
                    </Table.Td>
                    <Table.Td>
                      <Group gap={7} wrap="wrap">
                        {variants.map((variant, index) => (
                          <Fragment key={`${benchmark}-${variant}`}>
                            {index > 0 && (
                              <Text size="xs" c="dimmed" aria-hidden>·</Text>
                            )}
                            <Text
                              size="xs"
                              fw={variant === "plain" ? 700 : 600}
                              c={variant === "plain" ? undefined : "dimmed"}
                            >
                              {variant}
                              {!isPlainModulation(variant) && (
                                <Text span size="xs" fw={400} c="dimmed" title="Stored seeds">
                                  {" "}({variantSeeds(seeds, benchmark, variant).join(", ")})
                                </Text>
                              )}
                            </Text>
                          </Fragment>
                        ))}
                      </Group>
                    </Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </ScrollArea.Autosize>
        </Tabs.Panel>
      </Tabs>
    </Card>
  );
}
