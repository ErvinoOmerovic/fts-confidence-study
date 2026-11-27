/**
 * remark-math uses dollar delimiters, while model responses commonly use the
 * equivalent LaTeX \(...\) and \[...\] forms. Normalize those forms without
 * touching inline or fenced code, where the characters should remain literal.
 */
export function normalizeMathDelimiters(content: string): string {
  let result = "";
  let index = 0;

  while (index < content.length) {
    if (content[index] === "`") {
      const delimiterLength = countRun(content, index, "`");
      const delimiter = "`".repeat(delimiterLength);
      const closingIndex = content.indexOf(delimiter, index + delimiterLength);

      if (closingIndex === -1) return result + content.slice(index);

      const end = closingIndex + delimiterLength;
      result += content.slice(index, end);
      index = end;
      continue;
    }

    if (content[index] === "\\") {
      const slashCount = countRun(content, index, "\\");
      const delimiter = content[index + slashCount];

      if (slashCount === 1 && delimiter && "()[]".includes(delimiter)) {
        if (delimiter === "(" || delimiter === ")") {
          result += "$";
        } else {
          result += delimiter === "[" ? "\n\n$$\n" : "\n$$\n\n";
        }
        index += 2;
        continue;
      }

      result += "\\".repeat(slashCount);
      index += slashCount;
      continue;
    }

    result += content[index];
    index += 1;
  }

  return result;
}

function countRun(content: string, start: number, character: string): number {
  let end = start;
  while (content[end] === character) end += 1;
  return end - start;
}
