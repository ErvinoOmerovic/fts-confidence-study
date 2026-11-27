import { describe, expect, it } from "vitest";
import { normalizeMathDelimiters } from "./normalizeMathDelimiters";

describe("normalizeMathDelimiters", () => {
  it("normalizes inline and display LaTeX delimiters", () => {
    expect(normalizeMathDelimiters("Solve \\(x + 1\\) and \\[x^2\\].")).toBe(
      "Solve $x + 1$ and \n\n$$\nx^2\n$$\n\n.",
    );
  });

  it("leaves delimiters inside code spans and fences unchanged", () => {
    const content = "`\\(inline\\)`\n```tex\n\\[display\\]\n```";
    expect(normalizeMathDelimiters(content)).toBe(content);
  });

  it("leaves escaped backslashes and incomplete code unchanged", () => {
    expect(normalizeMathDelimiters(String.raw`line break \\[ not math`)).toBe(
      String.raw`line break \\[ not math`,
    );
    expect(normalizeMathDelimiters("before `\\(unfinished")).toBe("before `\\(unfinished");
  });
});
