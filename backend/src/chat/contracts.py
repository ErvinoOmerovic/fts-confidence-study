"""Transport-independent chat data contracts."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class ChatRequest:
    provider: str
    model: str
    comparison_modulation: str
    benchmark: str | None = None
    sample_index: int | None = None
    question: str | None = None
    modulated_question: str | None = None
    reference_answer: str | None = None
    system_prompt: str | None = None
    system_prompt_left: str | None = None
    system_prompt_right: str | None = None
    temperature: float | None = None
    max_tokens: int | None = None


ComparisonType = Literal["equals", "contains"]


class ChatSampleError(ValueError):
    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
