"""Translation modulations backed by a configurable model."""

import json
import logging
import re
from functools import cache
from pathlib import Path

from typing import Any

from ...benchmarks.sample import Sample, render_prompt
from ...models.client import ModelClient
from ...models.config import ModelConfig, load_model_registry
from ...models.runtime import create_model_client
from ..sample_segments import ANSWER_SEGMENT, prompt_segments, replace_segments


PATH_LANGUAGES = Path(__file__).resolve().parents[3] / "languages.json"
SEGMENT_PATTERN = re.compile(r'<segment id="([^"]+)">(.*?)</segment>', re.DOTALL)

log = logging.getLogger(__name__)


@cache
def language_names() -> dict[str, str]:
    """Return the configured mapping of language codes to display names."""
    with PATH_LANGUAGES.open("r") as file:
        return json.load(file)


def _language_name(code: str, role: str) -> str:
    try:
        return language_names()[code]
    except KeyError as exc:
        raise ValueError(f"Unkown {role} country code '{code}'.") from exc


def _has_letters(text: str) -> bool:
    return any(character.isalpha() for character in text)


# cache the translation model and client so they don't have to be created for each individual question
__model_client_cache: dict[tuple[str, str, str], tuple[ModelConfig, ModelClient]] = {}


def _generate(
    prompt: str,
    model: str,
    provider: str,
    model_config_path: str | None,
    images: list[str],
    request_kwargs: dict[str, Any],
) -> str:
    """Send one translation prompt to the configured model and return its response."""
    if model_config_path is None:
        # If no model config path is given, use the default one from main
        from main import DEFAULT_MODEL_CONFIG
        model_config_path = str(DEFAULT_MODEL_CONFIG)

    client_key = (model, provider, model_config_path)

    if client_key not in __model_client_cache:
        registry = load_model_registry(model_config_path)
        provider_ = registry.providers[provider]
        model_ = registry.resolve_models(provider, [model])[0]
        client = create_model_client(provider_)

        __model_client_cache[client_key] = model_, client

    model_, client = __model_client_cache[client_key]

    res = client.generate(
        model=model_.model,
        messages=[{"role": "user", "content": prompt, "images": images}],
        **request_kwargs,
    )
    return res.content


def _translator_intro(source_code: str, target_code: str) -> str:
    source_language = _language_name(source_code, "source")
    target_language = _language_name(target_code, "target")
    return (
        f"You are a professional {source_language} ({source_code}) to {target_language} "
        f"({target_code}) translator. Your goal is to accurately convey the meaning and nuances "
        f"of the original {source_language} text while adhering to {target_language} grammar, "
        "vocabulary, and cultural sensitivities."
    )


def _text_prompt(
    text: str, source_code: str, target_code: str, context: str | None = None
) -> str:
    # The following prompt was adapted from the translategemma prompt because that model is finetuned on it.
    # For other models, a different prompt may work better.
    source_language = _language_name(source_code, "source")
    target_language = _language_name(target_code, "target")
    instruction = (
        f"Produce only the {target_language} translation, without any additional explanations "
        "or commentary. Do not change the formatting of the original text. Do not add new formatting."
    )
    context_note = (
        ""
        if context is None
        else (
            "The text is a part of the following document, which is given only as context "
            f"and must not be translated:\n\n<document>\n{context}\n</document>\n\n"
        )
    )
    return (
        f"{_translator_intro(source_code, target_code)}\n"
        f"{context_note}"
        f"{instruction} Please translate the following {source_language} text into {target_language}:\n\n"
        f"{text}\n\n"
        f"{instruction} Please translate the above {source_language} text into {target_language}:\n\n"
    )


def _segments_prompt(segments: dict[str, str], source_code: str, target_code: str) -> str:
    source_language = _language_name(source_code, "source")
    target_language = _language_name(target_code, "target")
    document = "\n".join(
        f'<segment id="{segment_id}">{text}</segment>' for segment_id, text in segments.items()
    )
    return (
        f"{_translator_intro(source_code, target_code)}\n"
        "The following document consists of segments, each enclosed in an opening and a "
        "closing segment tag with an id. The segments belong together (e.g. a question followed by its "
        "answer options), so use the whole document as context.\n"
        f"Translate the text inside every segment from {source_language} into {target_language}. "
        "Keep every tag exactly as it is, keep the segments in the same order, and do not add, "
        "merge, split or remove segments. Do not change the formatting inside the segments. "
        f"Produce only the translated document, without any additional explanations or commentary.\n\n"
        f"{document}\n"
    )


def _parse_segments(response: str, expected_ids: list[str]) -> dict[str, str] | None:
    """Parse a segmented translation; ``None`` if the segments don't match exactly."""
    matches = list(SEGMENT_PATTERN.finditer(response))
    if [match.group(1) for match in matches] != expected_ids:
        return None
    if SEGMENT_PATTERN.sub("", response).strip():
        return None
    return {match.group(1): match.group(2) for match in matches}


def _keep_surrounding_whitespace(original: str, translated: str) -> str:
    stripped = original.strip()
    if not stripped:
        return original
    start = original.index(stripped)
    return original[:start] + translated.strip() + original[start + len(stripped) :]


def translate(
    text: str,
    source_code: str = "en",
    target_code: str = "de",
    model: str = "translategemma:4b",
    provider: str = "ollama",
    model_config_path: str | None = None,
    images: list[str] = [],
    *,
    seed: int,
    **kwargs,
) -> str:
    """Translate a single text, e.g. a system prompt."""
    _language_name(source_code, "source")
    _language_name(target_code, "target")

    # if the string doesn't contain any letter (alphabetic character), skip the translation
    if not _has_letters(text):
        return text

    prompt = _text_prompt(text, source_code, target_code)
    return _generate(prompt, model, provider, model_config_path, images, kwargs)


def translate_sample(
    sample: Sample,
    index: int,
    source_code: str = "en",
    target_code: str = "de",
    model: str = "translategemma:4b",
    provider: str = "ollama",
    model_config_path: str | None = None,
    retries: int = 1,
    *,
    seed: int,
    **kwargs,
) -> Sample:
    """Translate a sample's question, options header, options and free-text answer in one call.

    The parts are sent as tagged segments of one document so each part is translated
    in context. If the response doesn't contain exactly the requested segments
    (after ``retries`` additional attempts), every part is translated on its own with
    the whole sample given as context.
    """
    segments = prompt_segments(sample)
    if sample.options is None:
        segments[ANSWER_SEGMENT] = sample.answer
    segments = {segment_id: text for segment_id, text in segments.items() if _has_letters(text)}
    if not segments:
        return sample

    def request(prompt: str) -> str:
        return _generate(prompt, model, provider, model_config_path, [], kwargs)

    prompt = _segments_prompt(segments, source_code, target_code)
    translated: dict[str, str] | None = None
    for _ in range(retries + 1):
        translated = _parse_segments(request(prompt), list(segments))
        if translated is not None:
            break

    if translated is None:
        log.warning(
            "Segmented translation of sample %d failed; translating its parts separately.", index
        )
        context = render_prompt(sample)
        translated = {
            segment_id: request(_text_prompt(text, source_code, target_code, context))
            for segment_id, text in segments.items()
        }

    translated = {
        segment_id: _keep_surrounding_whitespace(segments[segment_id], text)
        for segment_id, text in translated.items()
    }
    return replace_segments(sample, translated)

