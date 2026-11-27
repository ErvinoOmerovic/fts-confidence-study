from src.formatting import NestedText


def test_nested_text_displays_branching_values_and_indents_children():
    listing = NestedText(names=["Benchmark", "Modulation", "Prompt"])
    listing.add("math", "plain", "default")
    listing.add("math", "translated", "German")

    assert str(listing) == "- Modulation: plain\n- Modulation: translated"


def test_nested_text_force_depth_keeps_unambiguous_levels():
    listing = NestedText(force_depth=2, names=["Benchmark", "Modulation"])
    listing.add("math", "plain", "default")

    assert str(listing) == "- Benchmark: math\n  - Modulation: plain"
