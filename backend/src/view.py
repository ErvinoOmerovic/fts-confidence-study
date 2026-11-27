from typing import Any, Generator, overload, Optional, Protocol, Self


def _parse_range(
    start: Optional[int],
    stop: Optional[int],
    step: Optional[int],
    size: int,
    truncate: bool,
) -> tuple[int, int, int]:
    """
    convert a `(start, stop, step)` tuple such that it mimics the behavior of slicing a list.
    The output value for `start` can only take values from 0 to `size-1`, whereas `stop` can go from -1 to `size`.
    """
    if step == 0:
        raise ValueError("Step size must be non-zero.")

    step_ = 1 if step is None else step

    if start is None:
        start_ = 0 if step_ > 0 else size - 1
    elif truncate:
        if start < -size:
            if step_ > 0:
                start_ = 0
            else:
                start_ = -1
        elif start < 0:
            start_ = start + size
        elif start >= size:
            if step_ < 0:
                start_ = size - 1
            else:
                start_ = size
        else:
            start_ = start
    else:
        start_ = start

    if stop is None:
        stop_ = size if step_ > 0 else -1
    elif truncate:
        if stop < -size:
            if step_ > 0:
                stop_ = 0
            else:
                stop_ = -1
        elif stop < 0:
            stop_ = stop + size
        elif stop > size:
            stop_ = size
        else:
            stop_ = stop
    else:
        stop_ = stop

    return start_, stop_, step_


def sign(a: int) -> int:
    return [[-1, 1], [0]][a == 0][a > 0]


class SizedSupportsGetItem(Protocol):
    def __len__(self) -> int: ...
    def __getitem__(self, __key) -> Any: ...


class View[T: SizedSupportsGetItem]:
    @overload
    def __init__(self, data: T) -> None: ...
    @overload
    def __init__(
        self,
        data: T,
        start: Optional[int] = None,
        stop: Optional[int] = None,
        step: Optional[int] = None,
    ) -> None: ...
    def __init__(
        self,
        data: T,
        start: Optional[int] = None,
        stop: Optional[int] = None,
        step: Optional[int] = None,
    ) -> None:
        self.data = data
        size = len(data)

        if size == 0:
            self.start, self.stop, self.step = 0, 0, 1
        else:
            self.start, self.stop, self.step = _parse_range(
                start, stop, step, size, truncate=False
            )

    def __len__(self) -> int:
        return (
            max(-1, (sign(self.step) * (self.stop - self.start) - 1)) // abs(self.step)
            + 1
        )

    @overload
    def __getitem__(self, i: int) -> Any: ...
    @overload
    def __getitem__(self, i: slice) -> Self: ...
    def __getitem__(self, i: int | slice) -> Any | Self:
        size = len(self)

        if isinstance(i, slice):
            i_start, i_stop, i_step = _parse_range(
                i.start, i.stop, i.step, size, truncate=True
            )

            new_start = self._i_tilde(i_start)
            new_stop = self._i_tilde(i_stop)
            new_step = i_step * self.step

            return View(self.data, new_start, new_stop, new_step)

        if i >= size:
            raise IndexError(f"Index {i} too large for View of size {size}")
        elif i < -size:
            raise IndexError(f"Index {i} too small for View of size {size}")

        return self.data[self._i_tilde(i)]

    def __iter__(self) -> Generator[Any, None, None]:
        for i in range(len(self)):
            yield self[i]

    def __eq__(self, o: object) -> bool:
        if not isinstance(o, View):
            return False

        return (
            self.data == o.data
            and self.start == o.start
            and self.stop == o.stop
            and self.step == o.step
        )

    def _i_tilde(self, i: int) -> int:
        return self.start + i * self.step

    def tolist(self) -> list:
        out = [self.data[i] for i in range(self.start, self.stop, self.step)]

        return out

    def __str__(self) -> str:
        return f"View(start={self.start}, stop={self.stop}, step={self.step}, data={self.data})"
