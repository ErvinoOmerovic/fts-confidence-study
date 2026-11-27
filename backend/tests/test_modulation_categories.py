from src.modulations import MODULATIONS, modulation_definition_details
from src.modulations.modulation import Modulation


def test_builtin_modulations_have_categories():
    assert MODULATIONS["rude"].category == "tone"
    assert MODULATIONS["optionshuffle"].category == "structure"
    assert MODULATIONS["typos"].category == "structure"
    assert MODULATIONS["distractor"].category == "cognitive"
    assert MODULATIONS["de"].category == "language"
    assert MODULATIONS["plain"].category == "plain"


def test_composed_modulation_has_mix_category():
    composed = MODULATIONS["optionshuffle"] * MODULATIONS["rude"]

    assert composed.category == "mix"


def test_default_category_is_other():
    assert Modulation("something", seed=0).category == "other"


def test_definition_details_include_category():
    details = {detail["name"]: detail for detail in modulation_definition_details()}

    assert details["rude"]["category"] == "tone"
    assert details["optionshuffle"]["category"] == "structure"
