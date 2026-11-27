"""Functions that modulation configurations are built from.

Every function receives the modulation's ``seed`` as a keyword argument, whether or
not it uses it. Text functions have the signature ``fn(text, **args, seed)``,
sample functions ``fn(sample, index, **args, seed)``.
"""

from .append import append
from .distractor import distractor
from .insert_punctuation import insert_punctuation
from .prepend import prepend
from .shuffle_options import shuffle_options
from .translate import translate, translate_sample
from .typos import typos


__all__ = [
    "append",
    "distractor",
    "insert_punctuation",
    "prepend",
    "shuffle_options",
    "translate",
    "translate_sample",
    "typos",
]
