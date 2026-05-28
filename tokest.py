"""Token estimate reporter with pluggable heuristics."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List


@dataclass(frozen=True)
class Estimate:
    tokens: int
    chars: int
    words: int


def heuristic_v1(text: str) -> Estimate:
    '''Estimate tokens from words, punctuation, and long-word surcharges.'''
    words = text.split()
    punctuation = [char for char in text if not char.isalnum() and not char.isspace()]
    long_word_extra = sum(max(0, (len(word) - 8 + 3) // 4) for word in words)
    return Estimate(len(words) + len(punctuation) + long_word_extra, len(text), len(words))


def heuristic_chars(text: str) -> Estimate:
    '''Estimate tokens with a rough four-characters-per-token rule.'''
    words = text.split()
    tokens = max(1, (len(text) + 3) // 4) if text else 0
    return Estimate(tokens, len(text), len(words))


Heuristic = Callable[[str], Estimate]
_HEURISTICS: Dict[str, Heuristic] = {
    'heuristic-v1': heuristic_v1,
    'chars': heuristic_chars,
}


def available_models() -> List[str]:
    '''Return registered model names in stable order.'''
    return sorted(_HEURISTICS)


def get_heuristic(name: str) -> Heuristic:
    '''Look up a heuristic or raise ValueError for an unknown name.'''
    try:
        return _HEURISTICS[name]
    except KeyError as exc:
        raise ValueError(f'unknown model: {name}') from exc
