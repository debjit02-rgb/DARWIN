"""Optional model-only fallback for the internal signature task."""
from dataclasses import dataclass
from keyword import iskeyword

from .engine import Policy


@dataclass(frozen=True)
class Decision:
    answer: str
    fallback: bool
    calls: int


def choose(baseline, candidate):
    """Keep an explicit nonempty list over an empty challenger. No test labels."""
    if candidate == "(none)" and baseline != "(none)":
        names = baseline.split(", ")
        if len(names) == len(set(names)) and all(
            name.isidentifier() and not iskeyword(name) for name in names
        ):
            return baseline
    return candidate


def predict(chat, policy, question):
    """Lazy second model call. Use only in a separately budgeted experiment."""
    def ask(instructions):
        answer = chat(instructions, question, "inference")
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Empty model response")
        return answer.strip()

    candidate = ask(policy.instructions())
    if candidate != "(none)" or policy == Policy():
        return Decision(candidate, False, 1)
    original = ask(Policy().instructions())
    answer = choose(original, candidate)
    return Decision(answer, answer != candidate, 2)
