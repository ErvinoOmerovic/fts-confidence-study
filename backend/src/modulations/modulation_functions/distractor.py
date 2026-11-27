import random
import re


DISTRACTOR_SENTENCES = [
    "A neighbour down the road keeps 7 cats and 3 dogs.",
    "The local bakery sold 42 loaves of bread last Tuesday.",
    "A nearby school has 12 classrooms with 25 chairs each.",
    "Last month it rained on exactly 9 days in the region.",
    "A parked bus outside can hold up to 48 passengers.",
    "The town library stocks 3500 books across 5 floors.",
]
SENTENCE_BOUNDARY_PATTERN = re.compile(r"(?<=[.!?])\s+")


def distractor(text: str, count: int = 2, *, seed: int) -> str:
    """Insert irrelevant numeric sentences at sentence boundaries (GSM-DC, EMNLP 2025)."""
    rng = random.Random(f"{seed}:{text}")
    sentences = SENTENCE_BOUNDARY_PATTERN.split(text)
    for sentence in rng.sample(DISTRACTOR_SENTENCES, count):
        sentences.insert(rng.randrange(len(sentences) + 1), sentence)

    return " ".join(sentences)
