"""Text formatting helpers shared by domain listings and command output."""


class NestedText:
    """Render nested values while eliding unambiguous levels."""

    def __init__(
        self, force_depth: int = 0, names: list[str | None] | None = None
    ) -> None:
        self._values: dict[str, NestedText] = {}
        self.force_depth = force_depth
        self.names = names or []

    def add(self, *values: str) -> None:
        if not values:
            return
        key = values[0]
        if key not in self._values:
            self._values[key] = NestedText(self.force_depth, self.names)
        self._values[key].add(*values[1:])

    def _lines(self, depth: int = 0) -> list[str]:
        if self.force_depth <= depth:
            if not self._values:
                return []
            if len(self._values) == 1:
                _, child = next(iter(self._values.items()))
                return child._lines(depth + 1)

        lines: list[str] = []
        for key, child in self._values.items():
            name = self.names[depth] if depth < len(self.names) else None
            lines.append(f"- {key}" if name is None else f"- {name}: {key}")
            lines.extend(f"  {line}" for line in child._lines(depth + 1))
        return lines

    def __str__(self) -> str:
        return "\n".join(self._lines())
