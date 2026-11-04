from __future__ import annotations

import re
from dataclasses import dataclass, field

_ROW = re.compile(r"^\|\s*([A-Za-z ]+?)\s*\|([^|]+)\|([^|]+)\|([^|]+)\|\s*$")
_SUMMARY = re.compile(
    r"^(Classical|NNUE|Final) evaluation\s+([+-]?\d+\.\d+)\s+\(white side\)", re.MULTILINE
)


@dataclass(frozen=True, slots=True)
class TermScore:
    """Jedna składowa; wartości w pionkach, None gdy silnik wypisał '----'."""

    white_mg: float | None
    white_eg: float | None
    black_mg: float | None
    black_eg: float | None
    total_mg: float | None
    total_eg: float | None


@dataclass(frozen=True, slots=True)
class ClassicEval:
    terms: dict[str, TermScore] = field(default_factory=dict)
    classical: float | None = None
    nnue: float | None = None
    final: float | None = None


def _pair(cell: str) -> tuple[float | None, float | None] | None:
    tokens = cell.split()
    if len(tokens) != 2:
        return None
    values: list[float | None] = []
    for tok in tokens:
        if set(tok) == {"-"}:
            values.append(None)
            continue
        try:
            values.append(float(tok))
        except ValueError:
            return None
    return values[0], values[1]


def parse_eval_output(text: str) -> ClassicEval:
    terms: dict[str, TermScore] = {}
    for line in text.splitlines():
        m = _ROW.match(line)
        if not m:
            continue
        pairs = [_pair(m.group(i)) for i in (2, 3, 4)]
        if any(p is None for p in pairs):
            continue  # wiersze nagłówkowe ("White", "MG EG")
        (wmg, weg), (bmg, beg), (tmg, teg) = pairs  # type: ignore[misc]
        terms[m.group(1)] = TermScore(wmg, weg, bmg, beg, tmg, teg)

    summary = {k.lower(): float(v) for k, v in _SUMMARY.findall(text)}
    return ClassicEval(
        terms=terms,
        classical=summary.get("classical"),
        nnue=summary.get("nnue"),
        final=summary.get("final"),
    )