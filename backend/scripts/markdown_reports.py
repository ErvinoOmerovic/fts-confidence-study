"""Gemeinsame Markdown-Darstellung bestehender Auswertungstexte.

Diese Funktionen ändern keine Kennzahlen. Sie ergänzen ausschließlich Titel,
Absätze, Tabellenköpfe und Codeblöcke für die lesbare Berichtsausgabe.
"""

import re


HEADINGS = {
    "Datenbasis und Auswertung",
    "Primäre Beschreibung: alle 50 Fragen",
    "Ergänzende Sensitivitätsbetrachtung: 47 Fragen",
    "Grenzen und weiteres Vorgehen",
}


def render_report(text: str) -> str:
    """Einen Bericht ohne zusätzliche TXT-Kopie als Markdown darstellen."""
    lines = text.splitlines()
    if not lines:
        return ""
    result = ["# " + lines[0].strip(), ""]
    table_open = False
    code = False
    for line in lines[1:]:
        clean = line.strip()
        command = clean.startswith(("uv run ", "uv sync ", "python ", "python3 "))
        if command and not code:
            result += ["", "```bash"]
            code = True
        elif not command and code:
            result += ["```", ""]
            code = False
        if command:
            result.append(clean)
        elif " | " in clean:
            # Die alten tabellarischen Auswertungstexte enthalten bereits Spalten.
            cells = clean.split(" | ")
            result.append("| " + " | ".join(cells) + " |")
            if not table_open:
                result.append("| " + " | ".join("---" for _ in cells) + " |")
            table_open = True
        elif clean in HEADINGS or (
            clean and len(clean) < 110 and clean.isupper()
        ):
            result += ["", "## " + clean, ""]
            table_open = False
        elif re.fullmatch(r"qwen-[\w-]+", clean):
            result += ["", "### " + clean, ""]
            table_open = False
        else:
            # Harte Umbrüche erhalten die zusammengehörigen statistischen Zeilen.
            result.append(line + ("  " if clean else ""))
            table_open = False
    if code:
        result.append("```")
    return re.sub(r"\n{3,}", "\n\n", "\n".join(result)).rstrip() + "\n"
