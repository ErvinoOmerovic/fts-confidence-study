"""Kleiner FTS-Pilot mit PRISM-Samples, Antwortprüfung und Provider-Clients.

Planung und Ausführung sind getrennt: Die Vorschau benötigt keinen API-Key.
Alte Konfigurationen behalten ihr bisheriges Antwortformat ohne JSON-Schema.
"""

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import subprocess
import time
import tomllib
from typing import Any
from uuid import uuid4

from dotenv import load_dotenv

from .benchmarks.sample import Sample, render_prompt
from .evaluation.answers import compare_answers, format_option_label
from .models import create_model_client, create_request_kwargs, load_model_registry

BACKEND = Path(__file__).resolve().parents[1]
CONDITIONS = ("original_en", "translation_de", "paraphrase_en", "typo_en")


def utc_now() -> str:
    """UTC-Zeit mit Zeitzone für rechnerübergreifend vergleichbare Protokolle."""
    return datetime.now(timezone.utc).isoformat()


def fingerprint(value: Any) -> str:
    """Stabile Prüfsumme über Inhalt, unabhängig von der Reihenfolge der JSON-Felder."""
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()


def redact(value: Any) -> Any:
    """Zugangsdaten auch aus zurückgespiegelten Fehlern und Metadaten entfernen."""
    if isinstance(value, dict):
        return {
            str(k): "[REDACTED]"
            if str(k).lower()
            in {"api_key", "authorization", "cookie", "set-cookie", "access_token"}
            else redact(v)
            for k, v in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [redact(v) for v in value]
    if isinstance(value, str):
        for name, secret in os.environ.items():
            if (
                any(s in name.upper() for s in ("KEY", "TOKEN", "SECRET"))
                and len(secret) >= 12
            ):
                value = value.replace(secret, "[REDACTED]")
        return re.sub(
            r"sk-or-v1-[A-Za-z0-9_-]+|Bearer\s+\S+|gh[pousr]_[A-Za-z0-9_]+",
            "[REDACTED]",
            value,
            flags=re.IGNORECASE,
        )
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    return value


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    # Doppelte Schlüssel sind mehrdeutig; kein stilles Überschreiben erlauben.
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("Duplicate response keys")
        out[key] = value
    return out


def parse_response(text: str, truth: int, option_count: int, confidence: bool) -> dict:
    """Unveränderte Rohantwort streng prüfen; fehlende Werte bleiben fehlend.

    Eine gültige Antwort bleibt auswertbar, selbst wenn ihre Konfidenz ungültig ist.
    Es gibt keine Reparatur und keine zusätzliche Nachfrage an das Modell.
    """
    result: dict[str, Any] = {
        "answer": None,
        "correct": None,
        "confidence": None,
        "issues": [],
    }
    try:
        data = json.loads(text, object_pairs_hook=_unique_object)
        if not isinstance(data, dict):
            raise ValueError("Response must be a JSON object")
    except (ValueError, TypeError):
        result["issues"].append("response_json")
        return result
    expected = {"answer", "confidence"} if confidence else {"answer"}
    if set(data) != expected:
        result["issues"].append("response_keys")
    answer = data.get("answer")
    if type(answer) is int and 1 <= answer <= option_count:
        result["answer"] = answer
        result["correct"] = compare_answers(
            str(truth),
            format_option_label(answer),
            comparison_type="equals",
            answer_extraction="whole",
            expected_format="option",
        )
    else:
        result["issues"].append("answer")
    if confidence:
        value = data.get("confidence")
        if (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
            and 0 <= value <= 100
        ):
            result["confidence"] = value
        else:
            result["issues"].append("confidence")
    return result


def response_format_schema(option_count: int, confidence: bool) -> dict[str, Any]:
    """Nur die Ausgabestruktur vorgeben, ohne Beispielantwort oder Konfidenzanker.

    Die Kontrollbedingung enthält bewusst kein Konfidenzfeld. Die unabhängige
    Antwortprüfung bleibt notwendig, auch wenn ein Anbieter das Schema akzeptiert.
    """
    properties: dict[str, Any] = {
        "answer": {"type": "integer", "enum": list(range(1, option_count + 1))}
    }
    if confidence:
        properties["confidence"] = {"type": "number", "minimum": 0, "maximum": 100}
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "fts_confidence" if confidence else "fts_control",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": properties,
                "required": list(properties),
                "additionalProperties": False,
            },
        },
    }


def build_plan(data_path: Path, config_path: Path) -> dict:
    """Alle Eingaben validieren und den vollständigen Ablauf ohne API-Aufruf planen."""
    data = json.loads(data_path.read_text())
    settings = tomllib.loads(config_path.read_text())
    registry = load_model_registry(config_path)
    # Ein explorativer Lauf darf mit dokumentierter Teilprüfung beauftragt werden.
    # Das ist eine Ausführungserlaubnis, keine nachträgliche vollständige Handprüfung.
    partial_review = settings.get("material_review_mode") == "partial_exploratory"
    authorization = data.get("execution_authorization", {})
    if partial_review and (
        settings.get("study_type") != "exploratory_method_pilot"
        or data.get("study_type") != "exploratory_method_pilot"
        or authorization.get("status") != "approved"
        or authorization.get("scope") != "exploratory_method_pilot"
        or data.get("material_review_policy", {}).get("mode") != "partial_exploratory"
    ):
        raise ValueError("Partial review requires explicit exploratory authorization")
    # Ohne neue Einstellung bleibt der ursprüngliche Vier-Bedingungen-Pilot unverändert.
    conditions = tuple(settings.get("conditions", CONDITIONS))
    controls = settings.get("include_original_controls", True)
    if (
        not conditions
        or len(set(conditions)) != len(conditions)
        or not set(conditions) <= set(CONDITIONS)
    ):
        raise ValueError("Invalid pilot conditions")
    if "original_en" not in conditions:
        raise ValueError("Original questions are required as the baseline")
    # Jeder Auftrag ist ein frischer Kontext; Wiederholungen teilen keinen Chatverlauf.
    jobs = []
    ids = [item["source_id"] for item in data["items"]]
    if len(set(ids)) != len(ids) or not ids:
        raise ValueError("Pilot source IDs must be non-empty and unique")
    repetitions = settings["repetitions"]
    if type(repetitions) is not int or repetitions < 1:
        raise ValueError("Repetitions must be positive")
    for item in data["items"]:
        variants = item["variants"]
        original = variants["original_en"]
        if set(variants) != set(conditions):
            raise ValueError("Variants must match the configured conditions")
        if original != {
            "question": item["original_question"],
            "options": item["original_options"],
        }:
            raise ValueError("Original variant differs from the preserved source")
        if type(item["answer"]) is not int or not 1 <= item["answer"] <= len(
            original["options"]
        ):
            raise ValueError("Reference answer is outside the options")
        # Im Originalfragen-Screening werden keine künstlichen Varianten erzeugt.
        if "typo_en" in conditions:
            typo = item["typo"]
            before, after = typo["from"], typo["to"]
            changes = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
            if (
                len(before) != len(after)
                or len(changes) != 2
                or changes[1] != changes[0] + 1
                or before[changes[0]] != after[changes[1]]
                or before[changes[1]] != after[changes[0]]
                or before not in original["question"]
                or variants["typo_en"]["question"]
                != original["question"].replace(before, after, 1)
            ):
                raise ValueError(
                    "Typo must be exactly one documented adjacent transposition"
                )
        # Antwortpositionen bleiben erhalten, damit Labels in allen Varianten passen.
        for condition in conditions:
            variant = variants[condition]
            if not variant["question"].strip() or len(variant["options"]) != len(
                original["options"]
            ):
                raise ValueError("Variants must retain all answer positions")
            if (
                condition != "translation_de"
                and variant["options"] != original["options"]
            ):
                raise ValueError("Only the German condition may change option texts")
            for confidence in (
                [True, False] if condition == "original_en" and controls else [True]
            ):
                instruction = settings[
                    "confidence_instruction" if confidence else "control_instruction"
                ]
                messages = [
                    {
                        "role": "system",
                        "content": settings["system_base"] + "\n" + instruction,
                    },
                    {
                        "role": "user",
                        "content": render_prompt(
                            Sample(
                                variant["question"],
                                str(item["answer"]),
                                tuple(variant["options"]),
                            )
                        ),
                    },
                ]
                if (
                    sum(len(m["content"].encode()) for m in messages) + 256
                    > settings["estimated_input_token_ceiling"]
                ):
                    raise ValueError(
                        "Prompt exceeds the conservative input planning allowance"
                    )
                for provider in registry.providers.values():
                    for model in registry.models[provider.name]:
                        kwargs = create_request_kwargs(
                            provider,
                            model,
                            temperature=settings["temperature"],
                            max_tokens=settings["max_tokens"],
                        )
                        # Nur neue, ausdrücklich aktivierte Pläne nutzen das Schema.
                        # Alte Konfigurationen und Rohdaten werden nicht umgedeutet.
                        if settings.get("structured_outputs", False):
                            kwargs["response_format"] = response_format_schema(
                                len(variant["options"]), confidence
                            )
                        # UTF-8-Bytes plus Reserve dienen als konservative Planung,
                        # nicht als exakte Tokenzählung. Das Schema zählt ebenfalls.
                        input_bytes = sum(len(m["content"].encode()) for m in messages)
                        input_bytes += len(
                            json.dumps(kwargs.get("response_format", {})).encode()
                        )
                        if (
                            input_bytes + 256
                            > settings["estimated_input_token_ceiling"]
                        ):
                            raise ValueError("Prompt and schema exceed input allowance")
                        route = kwargs["extra_body"]["provider"]
                        if (
                            len(route.get("only", [])) != 1
                            or route.get("allow_fallbacks") is not False
                        ):
                            raise ValueError(
                                "Pilot requires one fixed provider endpoint without fallback"
                            )
                        rates = route["max_price"]
                        reserve = (
                            settings["estimated_input_token_ceiling"] * rates["prompt"]
                            + settings["max_tokens"] * rates["completion"]
                        ) / 1_000_000
                        for repetition in range(1, repetitions + 1):
                            jobs.append(
                                {
                                    "source_id": item["source_id"],
                                    "source_index": item["source_index"],
                                    "condition": condition,
                                    "confidence_requested": confidence,
                                    "human_review_status": item["human_review_status"],
                                    "truth": item["answer"],
                                    "option_count": len(variant["options"]),
                                    "provider": provider.name,
                                    "model_alias": model.name,
                                    "model": model.model,
                                    "repetition": repetition,
                                    "messages": messages,
                                    "request_kwargs": kwargs,
                                    "transport": {
                                        "timeout_seconds": provider.timeout,
                                        "sdk_max_retries": provider.max_retries,
                                        "base_url": provider.base_url,
                                    },
                                    "cost_reserve_usd": reserve,
                                }
                            )
    if partial_review:
        # Jeder Auftrag erhält seinen tatsächlichen Prüfstand und die Quellhinweise.
        by_id = {item["source_id"]: item for item in data["items"]}
        for job in jobs:
            item = by_id[job["source_id"]]
            job["material_review"] = item["variant_review"][job["condition"]]
            job["source_review_flags"] = item.get("review_flags", [])
    # Gespeicherter Seed macht die durchmischte Auftragsreihenfolge reproduzierbar.
    random.Random(settings["order_seed"]).shuffle(jobs)
    for i, job in enumerate(jobs, 1):
        job["sequence"] = i
    reserve = sum(job["cost_reserve_usd"] for job in jobs)
    if reserve > settings["budget_usd"]:
        raise ValueError("Planned cost reserve exceeds pilot budget")
    plan = {
        "mode": "review_only",
        "dataset": {
            k: data[k] for k in ("dataset", "subset", "revision", "split", "selection")
        },
        "question_count": len(ids),
        "request_count": len(jobs),
        "order_seed": settings["order_seed"],
        "budget_usd": settings["budget_usd"],
        "cost_reserve_usd": round(reserve, 8),
        "budget_note": "Conservative planning reserve, not an account-level spending limit; actual cost is checked after each response.",
        "data_sha256": hashlib.sha256(data_path.read_bytes()).hexdigest(),
        "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
        "pilot_code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "jobs": jobs,
    }
    if partial_review:
        plan["study_type"] = "exploratory_method_pilot"
        plan["material_review_policy"] = data["material_review_policy"]
        plan["execution_authorization"] = authorization
    plan["plan_sha256"] = fingerprint(plan)
    return plan


def _save_json(path: Path, value: Any) -> None:
    path.write_text(
        json.dumps(redact(value), ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )


def execute_plan(plan: dict, config_path: Path, output: Path) -> Path:
    """Einmal seriell ausführen, ohne Wiederanlauf oder automatische Wiederholungen."""
    # Die Freigabesperre greift vor dem Erstellen eines API-Clients.
    partial_authorized = (
        plan.get("study_type") == "exploratory_method_pilot"
        and plan.get("material_review_policy", {}).get("mode") == "partial_exploratory"
        and plan.get("execution_authorization", {}).get("status") == "approved"
        and plan.get("execution_authorization", {}).get("scope")
        == "exploratory_method_pilot"
    )
    if not partial_authorized and any(
        job["human_review_status"] != "approved" for job in plan["jobs"]
    ):
        raise ValueError(
            "Question variants are pending human review; live execution is disabled"
        )
    registry = load_model_registry(config_path)
    clients = {name: create_model_client(p) for name, p in registry.providers.items()}
    run_dir = output / (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + "_" + uuid4().hex[:8]
    )
    # Ein eigener Ordner verhindert das Überschreiben früherer Forschungsdaten.
    run_dir.mkdir(parents=True, exist_ok=False)
    _save_json(run_dir / "plan.json", plan)
    record: dict[str, Any] = {
        "mode": "live",
        "started_at": utc_now(),
        "plan_sha256": plan["plan_sha256"],
        "status": "running",
        "completed_requests": 0,
        "known_cost_usd": 0.0,
        "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=BACKEND)
        .decode()
        .strip(),
    }
    _save_json(run_dir / "run.json", record)
    try:
        with (run_dir / "responses.jsonl").open("x") as handle:
            for job in plan["jobs"]:
                if (
                    record["known_cost_usd"] + job["cost_reserve_usd"]
                    > plan["budget_usd"]
                ):
                    record["status"] = "stopped_budget"
                    break
                started, clock = utc_now(), time.monotonic()
                record["current_sequence"] = job["sequence"]
                record["request_started_at"] = started
                _save_json(run_dir / "run.json", record)
                # Vollständige Prompts und Einstellungen werden je Einzelaufruf erhalten.
                row = {**job, "started_at": started}
                try:
                    response = clients[job["provider"]].generate(
                        job["model"], job["messages"], **job["request_kwargs"]
                    )
                except Exception as exc:
                    row.update(
                        {
                            "response": None,
                            "answer": None,
                            "correct": None,
                            "confidence": None,
                            "issues": ["provider_error"],
                            "error": {
                                "type": type(exc).__name__,
                                "message": str(exc),
                                "body": getattr(exc, "body", None),
                            },
                            "cost_usd": None,
                        }
                    )
                    record["status"] = "stopped_provider_error"
                else:
                    row.update(
                        parse_response(
                            response.content,
                            job["truth"],
                            job["option_count"],
                            job["confidence_requested"],
                        )
                    )
                    # Rohantwort und Anbieter-Metadaten zusätzlich zur Auswertung sichern.
                    row["response"] = asdict(response)
                    metadata = response.metadata or {}
                    cost = (metadata.get("usage") or {}).get("cost")
                    row["cost_usd"] = cost
                    if (
                        metadata.get("choices")
                        and metadata["choices"][0].get("finish_reason") != "stop"
                    ):
                        row["issues"].append("finish_reason")
                    if (
                        not isinstance(cost, (int, float))
                        or isinstance(cost, bool)
                        or not math.isfinite(cost)
                        or cost < 0
                    ):
                        row["issues"].append("cost_unavailable")
                        record["status"] = "stopped_cost_unavailable"
                    else:
                        record["known_cost_usd"] += cost
                        if (
                            cost > job["cost_reserve_usd"]
                            or record["known_cost_usd"] > plan["budget_usd"]
                        ):
                            row["issues"].append("cost_above_reserve")
                            record["status"] = "stopped_cost_above_reserve"
                row.update(
                    {
                        "ended_at": utc_now(),
                        "duration_seconds": time.monotonic() - clock,
                    }
                )
                handle.write(
                    json.dumps(redact(row), ensure_ascii=False, allow_nan=False) + "\n"
                )
                # Nach jeder Antwort schreiben: Auch abgebrochene Läufe sind prüfbar.
                handle.flush()
                record["completed_requests"] += 1
                _save_json(run_dir / "run.json", record)
                if record["status"] != "running":
                    break
            else:
                record["status"] = "complete"
    finally:
        if record["status"] == "running":
            record["status"] = "interrupted"
        record["ended_at"] = utc_now()
        _save_json(run_dir / "run.json", record)
    return run_dir


def main() -> None:
    parser = argparse.ArgumentParser(
        description="FTS technical pilot; offline review by default"
    )
    parser.add_argument(
        "--data", type=Path, default=BACKEND / "data/fts_pilot/questions.json"
    )
    parser.add_argument(
        "--config", type=Path, default=BACKEND / "config/fts_pilot.toml"
    )
    parser.add_argument("--output", type=Path, default=BACKEND / "output/fts_pilot")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Send paid requests only after variants have been approved",
    )
    args = parser.parse_args()
    plan = build_plan(args.data, args.config)
    # Ohne --live werden weder .env noch API-Clients geladen.
    if args.live:
        load_dotenv(BACKEND / ".env")
        print(execute_plan(plan, args.config, args.output))
    else:
        args.output.mkdir(parents=True, exist_ok=True)
        target = args.output / ("review-plan-" + plan["plan_sha256"][:12] + ".json")
        if not target.exists():
            _save_json(target, plan)
        print(
            f"Review only: {plan['request_count']} planned requests; 0 sent. Plan: {target}"
        )


if __name__ == "__main__":
    main()
