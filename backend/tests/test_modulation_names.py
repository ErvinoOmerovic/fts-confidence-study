import pytest

from src.benchmarks.names import sanitize_modulation_name


@pytest.mark.parametrize(
    ("left", "right", "expected"),
    [
        ("plain", "", "plain"),
        ("", "plain", "plain"),
        ("translate", "plain", "translate"),
        ("translate", "rewrite", "rewrite_translate"),
        ("translate_plain", "plain_rewrite", "rewrite_translate"),
    ],
)
def test_sanitize_modulation_name_canonicalizes_compositions(left, right, expected):
    assert sanitize_modulation_name(left, right) == expected
