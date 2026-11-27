import { Code, TypographyStylesProvider } from "@mantine/core";
import "katex/dist/katex.min.css";
import rehypeKatex from "rehype-katex";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import { normalizeMathDelimiters } from "../normalizeMathDelimiters";

export function MarkdownContent({ content, dimmed = false }: { content: string; dimmed?: boolean }) {
  return (
    <TypographyStylesProvider
      c={dimmed ? "dimmed" : undefined}
      style={{
        fontSize: "var(--mantine-font-size-sm)",
        overflowWrap: "anywhere",
      }}
    >
      <ReactMarkdown
        remarkPlugins={[remarkGfm, remarkMath]}
        rehypePlugins={[rehypeKatex]}
        components={{
          code({ children, className, ...props }) {
            const isBlock = Boolean(className?.startsWith("language-"));
            return (
              <Code
                block={isBlock}
                {...props}
                style={isBlock ? { overflowX: "auto", whiteSpace: "pre" } : undefined}
              >
                {children}
              </Code>
            );
          },
        }}
      >
        {normalizeMathDelimiters(content)}
      </ReactMarkdown>
    </TypographyStylesProvider>
  );
}
