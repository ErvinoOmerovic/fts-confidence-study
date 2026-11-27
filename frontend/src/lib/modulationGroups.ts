import type { ModulationDefinitionOption } from "./types";

const CATEGORY_LABELS: Record<string, string> = {
  tone: "Tone",
  structure: "Structure",
  cognitive: "Cognitive",
  language: "Language",
  custom: "Custom",
  debug: "Debug",
  plain: "Plain",
};

const CATEGORY_ORDER = [...Object.values(CATEGORY_LABELS), "Other"];

export interface ModulationGroup {
  group: string;
  items: string[];
}

export interface ModulationBundle extends ModulationGroup {
  selected: string[];
}

export function categoryLabel(category: string): string {
  return CATEGORY_LABELS[category] ?? "Other";
}

function groupByCategory(
  entries: { name: string; category?: string }[]
): ModulationGroup[] {
  const byLabel = new Map<string, string[]>();
  for (const entry of entries) {
    const label = categoryLabel(entry.category ?? "");
    byLabel.set(label, [...(byLabel.get(label) ?? []), entry.name]);
  }

  return CATEGORY_ORDER.filter((label) => byLabel.has(label)).map((label) => ({
    group: label,
    items: (byLabel.get(label) ?? []).sort(),
  }));
}

export function groupModulations(
  details: ModulationDefinitionOption[]
): ModulationGroup[] {
  return groupByCategory(details.filter((detail) => detail.name !== "plain"));
}

export function groupRunModulations(
  names: string[],
  details: ModulationDefinitionOption[]
): ModulationGroup[] {
  const categories = new Map(details.map((detail) => [detail.name, detail.category]));
  return groupByCategory(
    names.map((name) => ({ name, category: categories.get(name) }))
  );
}

export function selectedBundles(
  groups: ModulationGroup[],
  selected: string[]
): ModulationBundle[] {
  return groups
    .map((group) => ({
      ...group,
      selected: group.items.filter((item) => selected.includes(item)),
    }))
    .filter((bundle) => bundle.selected.length > 0);
}

export function toggleBundle(group: ModulationGroup, selected: string[]): string[] {
  const withoutGroup = selected.filter((item) => !group.items.includes(item));
  const complete = group.items.every((item) => selected.includes(item));
  return complete ? withoutGroup : [...withoutGroup, ...group.items];
}

export function bundleLabel(bundle: ModulationBundle): string {
  return bundle.selected.length === 1
    ? bundle.selected[0]
    : `${bundle.group} (${bundle.selected.length}/${bundle.items.length})`;
}
