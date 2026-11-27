import { describe, expect, it } from "vitest";
import { judgeReasoningText, parseJudgeEvaluation } from "./judgeEvaluation";

describe("parseJudgeEvaluation", () => {
  it("parses provider JSON containing LaTeX and literal line breaks", () => {
    const evaluation = `{
      "correct": false,
      "reasoning": "The product of \\( f(x) = 4x - 5 \\) and \\( g(x) = 2x^2 - 4x + 2 \\) is not zero.
      - Compute the product:
        \\( 8x^3 - 26x^2 + 28x - 10 \\).
      - Reduce coefficients modulo 8."
    }`;

    const parsed = parseJudgeEvaluation(evaluation);
    expect(parsed).toEqual({
      kind: "parsed",
      value: {
        correct: false,
        reasoning:
          "The product of \\( f(x) = 4x - 5 \\) and \\( g(x) = 2x^2 - 4x + 2 \\) is not zero.\n      - Compute the product:\n        \\( 8x^3 - 26x^2 + 28x - 10 \\).\n      - Reduce coefficients modulo 8.",
      },
    });
  });

  it("keeps non-JSON responses available as raw text", () => {
    expect(parseJudgeEvaluation("The answer is incorrect.")).toEqual({ kind: "raw" });
  });

  it("parses reasoning supplied as an array of paragraphs", () => {
    const evaluation = `{
      "correct": false,
      "reasoning": [
        "Statement 1 is **true** for groups of order \\( p^2 \\).",
        "Statement 2 is **false** for non-unique Sylow \\( p \\)-subgroups."
      ]
    }`;

    const parsed = parseJudgeEvaluation(evaluation);
    expect(parsed).toEqual({
      kind: "parsed",
      value: {
        correct: false,
        reasoning: [
          "Statement 1 is **true** for groups of order \\( p^2 \\).",
          "Statement 2 is **false** for non-unique Sylow \\( p \\)-subgroups.",
        ],
      },
    });
    expect(parsed.kind === "parsed" && judgeReasoningText(parsed.value.reasoning)).toBe(
      "Statement 1 is **true** for groups of order \\( p^2 \\).\n\n" +
        "Statement 2 is **false** for non-unique Sylow \\( p \\)-subgroups."
    );
  });
});
