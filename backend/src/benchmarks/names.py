"""Naming and identity rules for benchmark variants."""


DEFAULT_SEED = 0
"""Seed of plain benchmarks and the default seed of modulated benchmarks."""


def sanitize_modulation_name(
    modulation_left: str, modulation_right: str = ""
) -> str:
    """Return the canonical name for an ordered modulation composition."""
    modulations = modulation_right.split("_") + modulation_left.split("_")
    modulations = [name for name in modulations if name not in {"", "plain"}]
    return "_".join(modulations) if modulations else "plain"


def variant_seed(modulation: str, seed: int) -> int:
    """Return the seed identifying a stored variant; plain variants always use the default seed."""
    if sanitize_modulation_name(modulation) == "plain":
        return DEFAULT_SEED
    return seed
