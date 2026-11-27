export type ParsedJudge =
  | { kind: "none" }
  | { kind: "parsed"; value: Record<string, unknown> }
  | { kind: "raw" };

export function parseJudgeEvaluation(raw: string | null): ParsedJudge {
  if (!raw) return { kind: "none" };

  const cleaned = raw
    .trim()
    .replace(/^```(?:json)?\s*/i, "")
    .replace(/\s*```$/, "")
    .trim();
  const normalized = escapeControlCharactersInStrings(
    cleaned.replace(/\\(?!["\\/bfnrtu])/g, "\\\\")
  );

  for (const candidate of [cleaned, normalized]) {
    try {
      const parsed = JSON.parse(candidate) as unknown;
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
        return { kind: "parsed", value: parsed as Record<string, unknown> };
      }
    } catch {
      // Try the normalized provider response before falling back to raw text.
    }
  }

  return { kind: "raw" };
}

export function judgeReasoningText(reasoning: unknown): string | null {
  if (typeof reasoning === "string") return reasoning;
  if (
    Array.isArray(reasoning) &&
    reasoning.every((paragraph): paragraph is string => typeof paragraph === "string")
  ) {
    return reasoning.join("\n\n");
  }
  return null;
}

function escapeControlCharactersInStrings(value: string): string {
  let result = "";
  let inString = false;
  let escaped = false;

  for (const character of value) {
    if (!inString) {
      result += character;
      if (character === '"') inString = true;
      continue;
    }

    if (escaped) {
      result += character;
      escaped = false;
      continue;
    }
    if (character === "\\") {
      result += character;
      escaped = true;
      continue;
    }
    if (character === '"') {
      result += character;
      inString = false;
      continue;
    }

    if (character === "\n") result += "\\n";
    else if (character === "\r") result += "\\r";
    else if (character === "\t") result += "\\t";
    else result += character;
  }

  return result;
}
