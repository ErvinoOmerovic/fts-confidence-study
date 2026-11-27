from dataclasses import dataclass
import json
import re
from typing import Any

from src.models import ModelClient


@dataclass(frozen=True)
class JudgeResult:
    correct: bool
    evaluation: str
    reasoning_tokens: int | None


JUDGE_SYSTEM_PROMPT = """
You are an impartial evaluation judge. Compare a candidate answer to the reference answer for the given question.
Return only a JSON object with:
- "correct": true if the candidate answer should be accepted, otherwise false
- "reasoning": a concise explanation
""".strip()


def evaluate_with_llm_judge(
    *,
    client: ModelClient,
    model: str,
    question: str,
    reference_answer: str,
    candidate_answer: str,
    system_prompt: str = JUDGE_SYSTEM_PROMPT,
    **kwargs: Any,
) -> JudgeResult:
    res = client.generate(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": "\n\n".join(
                    [
                        f"Question:\n{question}",
                        f"Reference answer:\n{reference_answer}",
                        f"Candidate answer:\n{candidate_answer}",
                    ]
                ),
            },
        ],
        **kwargs,
    )
    correct = _extract_correct(res.content)
    return JudgeResult(
        correct=correct,
        evaluation=res.content,
        reasoning_tokens=res.reasoning_tokens,
    )


def _extract_correct(content: str) -> bool:
    try:
        payload = _loads_json_object(content)
    except json.JSONDecodeError:
        return _extract_correct_from_text(content)

    return _coerce_correct(payload.get("correct"), content)


def _coerce_correct(value: Any, content: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "yes", "correct", "pass", "accepted"}:
            return True
        if normalized in {"false", "no", "incorrect", "fail", "rejected"}:
            return False
    raise ValueError(
        "LLM judge did not return a parseable 'correct' verdict. "
        f"Judge output: {content[:500]}"
    )


def _extract_correct_from_text(content: str) -> bool:
    match = re.search(
        r'"correct"\s*:\s*(true|false|"[^"]+")',
        content,
        flags=re.IGNORECASE,
    )
    if match is None:
        raise ValueError(
            "LLM judge did not return a parseable 'correct' verdict. "
            f"Judge output: {content[:500]}"
        )

    raw_value = match.group(1)
    if raw_value.startswith('"') and raw_value.endswith('"'):
        raw_value = raw_value[1:-1]
    return _coerce_correct(raw_value, content)


def _loads_json_object(content: str) -> dict[str, Any]:
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", content, flags=re.DOTALL)
        if match is None:
            raise ValueError(
                f"LLM judge did not return a JSON object. Judge output: {content[:500]}"
            )
        payload = json.loads(match.group(0))

    if not isinstance(payload, dict):
        raise ValueError(
            f"LLM judge did not return a JSON object. Judge output: {content[:500]}"
        )
    return payload
