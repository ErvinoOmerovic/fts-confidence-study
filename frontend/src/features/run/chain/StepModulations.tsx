import { Badge, Group } from "@mantine/core";
import { useModulationGroups } from "../../../lib/modulationDefinitions";
import { bundleLabel, selectedBundles } from "../../../lib/modulationGroups";

export function StepModulations({ modulations }: { modulations: string[] }) {
  const groups = useModulationGroups(modulations);
  return (
    <Group gap={4}>
      {selectedBundles(groups, modulations).map((bundle) => (
        <Badge
          key={bundle.group}
          variant="light"
          radius="sm"
          title={bundle.selected.join(", ")}
        >
          {bundleLabel(bundle)}
        </Badge>
      ))}
    </Group>
  );
}
