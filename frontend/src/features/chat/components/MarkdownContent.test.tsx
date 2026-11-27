import { MantineProvider } from "@mantine/core";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { MarkdownContent } from "./MarkdownContent";

describe("MarkdownContent", () => {
  it("renders model LaTeX as accessible KaTeX markup", () => {
    const markup = renderMarkdown(
      String.raw`Inline \(x + 1\) and display: \[x^2\]`,
    );

    expect(markup).toContain('class="katex"');
    expect(markup).toContain("x + 1");
    expect(markup).toContain('class="katex-display"');
  });

  it("keeps LaTeX-looking content in code literal", () => {
    const markup = renderMarkdown("`\\(x\\)`");

    expect(markup).not.toContain('class="katex"');
    expect(markup).toContain("\\(x\\)");
  });
});

function renderMarkdown(content: string): string {
  return renderToStaticMarkup(
    <MantineProvider>
      <MarkdownContent content={content} />
    </MantineProvider>,
  );
}
