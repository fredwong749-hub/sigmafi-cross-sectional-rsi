"""Training-only primitives for the synthetic P08a schedulers."""
from dataclasses import dataclass
from math import isfinite

ISLANDS = ("value", "momentum", "event")


@dataclass(frozen=True)
class Candidate:
    """Fully measured, hard-clear training receipt, with no validation fields."""
    request: str
    identity: str
    island: str
    fitness: float
    lcb: float
    ir: float
    turnover: float
    correlation: float
    complexity: int
    eligible: bool
    tokens: tuple[str, ...] = ()

    def __post_init__(self):
        if not all(isinstance(s, str) and s.strip() for s in (self.request, self.identity)):
            raise ValueError("missing identifier")
        if self.island not in ISLANDS or type(self.eligible) is not bool:
            raise ValueError("bad training receipt")
        if (any(type(x) not in (int, float) or not isfinite(x)
                for x in (self.fitness, self.lcb, self.ir, self.turnover, self.correlation))
                or self.turnover < 0 or not 0 <= self.correlation <= 1
                or type(self.complexity) is not int or self.complexity < 1):
            raise ValueError("invalid training measurement")
        if type(self.tokens) is not tuple or any(not isinstance(t, str) or not t for t in self.tokens):
            raise ValueError("invalid structural tokens")
