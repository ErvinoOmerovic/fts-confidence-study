import { describe, expect, it } from "vitest";
import {
  bundleLabel,
  categoryLabel,
  groupModulations,
  groupRunModulations,
  selectedBundles,
  toggleBundle,
} from "./modulationGroups";
import type { ModulationDefinitionOption } from "./types";

function detail(
  name: string,
  category: string
): ModulationDefinitionOption {
  return { name, type: "code", system_text: null, custom: false, category };
}

describe("groupModulations", () => {
  it("groups by category in fixed order and skips plain", () => {
    const groups = groupModulations([
      detail("plain", "plain"),
      detail("optionshuffle", "structure"),
      detail("rude", "tone"),
      detail("polite", "tone"),
      detail("de", "language"),
    ]);

    expect(groups).toEqual([
      { group: "Tone", items: ["polite", "rude"] },
      { group: "Structure", items: ["optionshuffle"] },
      { group: "Language", items: ["de"] },
    ]);
  });

  it("collects unknown categories under Other", () => {
    const groups = groupModulations([detail("mystery", "weird")]);

    expect(groups).toEqual([{ group: "Other", items: ["mystery"] }]);
  });
});

describe("groupRunModulations", () => {
  it("keeps plain and puts composed variants under Other", () => {
    const groups = groupRunModulations(
      ["plain", "rude", "polite", "polite_de"],
      [detail("plain", "plain"), detail("rude", "tone"), detail("polite", "tone")]
    );

    expect(groups).toEqual([
      { group: "Tone", items: ["polite", "rude"] },
      { group: "Plain", items: ["plain"] },
      { group: "Other", items: ["polite_de"] },
    ]);
  });
});

describe("modulation bundles", () => {
  const tone = { group: "Tone", items: ["polite", "rude", "threatening"] };
  const language = { group: "Language", items: ["de"] };

  it("selects a whole bundle and keeps other selections", () => {
    expect(toggleBundle(tone, ["de", "rude"])).toEqual([
      "de",
      "polite",
      "rude",
      "threatening",
    ]);
  });

  it("clears a bundle when it is already complete", () => {
    expect(toggleBundle(tone, ["polite", "de", "rude", "threatening"])).toEqual(["de"]);
  });

  it("returns only bundles with selected modulations", () => {
    expect(selectedBundles([tone, language], ["rude"])).toEqual([
      { ...tone, selected: ["rude"] },
    ]);
  });

  it("labels single selections by name and larger ones by bundle", () => {
    expect(bundleLabel({ ...tone, selected: ["rude"] })).toBe("rude");
    expect(bundleLabel({ ...tone, selected: ["polite", "rude"] })).toBe("Tone (2/3)");
  });
});

describe("categoryLabel", () => {
  it("maps known categories to their labels", () => {
    expect(categoryLabel("tone")).toBe("Tone");
    expect(categoryLabel("plain")).toBe("Plain");
  });

  it("falls back to Other", () => {
    expect(categoryLabel("weird")).toBe("Other");
  });
});
