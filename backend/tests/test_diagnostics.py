from src.database import append_debug_event, connect_to_result_database, get_debug_events
from src.evaluation.diagnostics import redact_diagnostic_value


def test_redact_diagnostic_value_hides_nested_credentials():
    payload = {
        "temperature": 0,
        "Authorization": "Bearer sensitive",
        "extra_body": {
            "api_key": "sensitive",
            "provider": {"order": ["first"]},
        },
        "items": [{"access_token": "sensitive", "name": "visible"}],
    }

    assert redact_diagnostic_value(payload) == {
        "temperature": 0,
        "Authorization": "[redacted]",
        "extra_body": {
            "api_key": "[redacted]",
            "provider": {"order": ["first"]},
        },
        "items": [{"access_token": "[redacted]", "name": "visible"}],
    }


def test_debug_events_are_persisted_and_pageable(tmp_path):
    path = tmp_path / "results.db"
    connection, _ = connect_to_result_database(path)
    connection.close()
    first = {
        "job_id": "job-1",
        "sequence": 1,
        "run_id": 3,
        "sample_index": 7,
        "timestamp": "2026-07-23T12:00:00+02:00",
        "stage": "provider_response",
        "level": "warning",
        "duration_seconds": 1.25,
        "payload": {"error_type": "answer_format"},
    }
    second = {
        **first,
        "sequence": 2,
        "stage": "result_persisted",
        "level": "info",
        "payload": {"result_id": 12},
    }
    append_debug_event(path, first)
    append_debug_event(path, second)

    assert get_debug_events(path, "job-1", after=1) == [second]
