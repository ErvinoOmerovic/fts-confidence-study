import importlib
import re
from collections.abc import Callable

import pytest

from src.benchmarks.sample import Sample

translate_module = importlib.import_module("src.modulations.modulation_functions.translate")
translate_sample = translate_module.translate_sample

MC_SAMPLE = Sample(
    question="Which city is the capital?",
    answer="2",
    options=("Lyon", "Paris", "42"),
)
SEGMENT = re.compile(r'<segment id="([^"]+)">(.*?)</segment>', re.DOTALL)


def segmented_reply(prompt: str) -> str:
    """Translate every segment of a segmented prompt by upper-casing it."""
    return "\n".join(
        f'<segment id="{segment_id}">{text.upper()}</segment>'
        for segment_id, text in SEGMENT.findall(prompt)
    )


replies: list[Callable[[str], str]] = []
"""Model replies for the next calls, each computed from the prompt."""


@pytest.fixture
def prompts(monkeypatch) -> list[str]:
    """Stub the model call and record every prompt sent to it."""
    sent: list[str] = []

    def generate(prompt: str, *args) -> str:
        sent.append(prompt)
        return replies.pop(0)(prompt)

    monkeypatch.setattr(translate_module, "_generate", generate)
    return sent


def test_translates_all_parts_in_one_call(prompts):
    replies[:] = [segmented_reply]

    translated = translate_sample(MC_SAMPLE, 0, seed=0)

    assert len(prompts) == 1
    assert translated == Sample(
        question="WHICH CITY IS THE CAPITAL?",
        answer="2",
        options=("LYON", "PARIS", "42"),
        options_header="OPTIONS:",
    )
    # parts without letters are neither sent nor changed
    assert 'id="option-3"' not in prompts[0]


def test_free_text_answer_is_translated_in_context(prompts):
    replies[:] = [segmented_reply]

    translated = translate_sample(Sample(question="Name a colour.", answer="red"), 0, seed=0)

    assert translated == Sample(question="NAME A COLOUR.", answer="RED")


def test_retries_once_when_segments_are_missing(prompts):
    replies[:] = [lambda prompt: "Here you go!", segmented_reply]

    translated = translate_sample(MC_SAMPLE, 0, seed=0)

    assert len(prompts) == 2
    assert translated.options_header == "OPTIONS:"


def test_falls_back_to_separate_calls_with_context(prompts):
    replies[:] = [lambda prompt: "garbage"] * 2 + [lambda prompt: " übersetzt "] * 4

    translated = translate_sample(MC_SAMPLE, 3, seed=0)

    assert len(prompts) == 6
    assert all("<document>" in prompt for prompt in prompts[2:])
    assert all(render_line in prompts[2] for render_line in ("[[1]] Lyon", "Options:"))
    assert translated == Sample(
        question="übersetzt",
        answer="2",
        options=("übersetzt", "übersetzt", "42"),
        options_header="übersetzt",
    )


def test_rejects_text_outside_segments(prompts):
    replies[:] = [
        lambda prompt: "Sure!\n" + segmented_reply(prompt),
        segmented_reply,
    ]

    translate_sample(MC_SAMPLE, 0, seed=0)

    assert len(prompts) == 2
