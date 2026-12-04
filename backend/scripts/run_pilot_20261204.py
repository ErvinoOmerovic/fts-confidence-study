"""Einmaliger Pilotstart mit zwei Vorabprüfungen innerhalb der 150 Anfragen."""

import json
from pathlib import Path
import sys

from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.fts_pilot import BACKEND, build_plan, execute_plan, fingerprint, utc_now


def main():
    # Vorabprüfung und Hauptteil verwenden denselben Plan; keine Zusatzanfragen.
    config = BACKEND / "config/fts_pilot.toml"
    plan = build_plan(BACKEND / "data/fts_pilot/questions.json", config)
    assert len(plan["jobs"]) == 150
    output = BACKEND / "output/fts_pilot_2026-12-04"
    output.mkdir(exist_ok=False)
    overall = {
        "started_at": utc_now(),
        "parent_plan_sha256": plan["plan_sha256"],
        "budget_usd": 1.0,
        "runs": [],
        "status": "preflight",
    }

    def save():
        (output / "execution.json").write_text(
            json.dumps(overall, ensure_ascii=False, indent=2) + "\n"
        )

    def part(jobs, budget):
        # Teilpläne behalten die ursprünglichen Sequenznummern und Prompts bei.
        result = {
            **plan,
            "jobs": jobs,
            "request_count": len(jobs),
            "budget_usd": budget,
            "parent_plan_sha256": plan["plan_sha256"],
            "cost_reserve_usd": sum(j["cost_reserve_usd"] for j in jobs),
        }
        result.pop("plan_sha256", None)
        result["plan_sha256"] = fingerprint(result)
        return result

    save()
    load_dotenv(BACKEND / ".env")
    selected = []
    seen = set()
    for job in plan["jobs"]:
        if job["model"] not in seen:
            selected.append(job)
            seen.add(job["model"])
    assert len(selected) == 2
    remaining = [
        j
        for j in plan["jobs"]
        if j["sequence"] not in {s["sequence"] for s in selected}
    ]
    assert len(remaining) == 148
    try:
        run = execute_plan(part(selected, 1.0), config, output)
        overall["runs"].append(str(run))
        save()
        state = json.loads((run / "run.json").read_text())
        rows = [
            json.loads(line)
            for line in (run / "responses.jsonl").read_text().splitlines()
        ]
        print(
            json.dumps(
                {
                    "phase": "preflight",
                    "status": state["status"],
                    "requests": len(rows),
                    "known_cost_usd": state["known_cost_usd"],
                    "issues": [row["issues"] for row in rows],
                }
            ),
            flush=True,
        )
        # Bei Problemen zuerst Rücksprache; keine Wiederholung oder andere Route.
        if (
            state["status"] != "complete"
            or len(rows) != 2
            or any(r["issues"] for r in rows)
        ):
            overall["status"] = "stopped_preflight"
            return
        spent = state["known_cost_usd"]
        assert 1.0 - spent >= sum(j["cost_reserve_usd"] for j in remaining)
        overall["status"] = "main"
        save()
        run = execute_plan(part(remaining, 1.0 - spent), config, output)
        overall["runs"].append(str(run))
        state = json.loads((run / "run.json").read_text())
        overall.update(
            status=state["status"], known_cost_usd=spent + state["known_cost_usd"]
        )
    finally:
        overall["ended_at"] = utc_now()
        save()
        print(json.dumps(overall), flush=True)


if __name__ == "__main__":
    main()
