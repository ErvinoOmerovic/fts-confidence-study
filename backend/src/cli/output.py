"""Output helpers for command-line workflows."""

from pathlib import Path
from typing import Any


class LogWriter:
    """Write nested command progress to a file, or discard it when disabled."""

    def __init__(self, path: str | Path | None, **field_sizes: int) -> None:
        self.file: Any
        if path is None:
            self.file = _NullFile()
        else:
            path = Path(path)
            path.parent.mkdir(parents=True, exist_ok=True)
            self.file = path.open("w")
        self.field_sizes = field_sizes
        self.field_names = list(field_sizes)
        self.count = {name: 0 for name in self.field_names}
        self.value = {name: "" for name in self.field_names}

    def change_size(self, **kwargs) -> None:
        if len(kwargs) != 1:
            for name, value in kwargs.items():
                self.update_status(**{name: value})
            return
        name, value = next(iter(kwargs.items()))
        if name not in self.field_names:
            raise ValueError(f"Unknown field name '{name}'.")
        self.field_sizes[name] = value

    def update_status(self, **kwargs) -> None:
        if len(kwargs) != 1:
            for name, value in kwargs.items():
                self.update_status(**{name: value})
            return
        name, value = next(iter(kwargs.items()))
        if name not in self.field_names:
            raise ValueError(f"Unknown field name '{name}'.")
        index = self.field_names.index(name)
        self.count[name] += 1
        self.value[name] = value
        for later_name in self.field_names[index + 1 :]:
            self.count[later_name] = 0
            self.value[later_name] = ""

    def log(self) -> None:
        status = " | ".join(
            f"{name}: {self.count[name]} / {self.field_sizes[name]} [{self.value[name]}]"
            for name in self.field_names
        )
        self.file.write(status + "\n")
        self.file.flush()

    def close(self) -> None:
        self.file.close()


class _NullFile:
    def write(self, *args, **kwargs) -> None:
        pass

    def flush(self) -> None:
        pass

    def close(self) -> None:
        pass
