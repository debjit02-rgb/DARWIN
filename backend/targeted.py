"""Development-only diagnosis. The exported agent sees only static instructions."""
from collections import Counter

# Tie order is fixed, independent of row order or held-out performance.
RULES = {
    "empty": "For zero required arguments emit exactly (none), including parentheses.",
    "format": "Return bare identifiers separated by comma and space, without wrappers or commentary.",
    "order": "Keep the declaration order even when some names are keyword-only.",
    "receiver": "For a bound method omit its first positional parameter. For a function keep the first required parameter.",
    "callable": "Exclude the callable name. Inspect only parameters inside the declaration.",
    "keyword": "After a bare star or variadic positional argument, include every keyword-only parameter without a default.",
    "extra": "Skip variadic collectors and parameters with defaults, including None. An annotation alone is not a default.",
    "missing": "Inspect every parameter without a default, including positional-only and keyword-only parameters.",
    "other": "Check each parameter separately for whether the caller must supply it. Use only declared names.",
}


def diagnose(question, expected, actual):
    from .audit import classify
    if expected == "(none)" and actual.casefold().strip(" ().") in ("", "none", "null", "[]"):
        return "empty"
    kind = classify(expected, actual)
    if kind in ("format", "order"):
        return kind
    names = set() if expected == "(none)" else set(expected.split(", "))
    answer = {x.strip() for x in actual.split(",")}
    if names and names == {x.strip(" []'\"") for x in answer}:
        return "format"
    mode, _, signature = question.partition("\nSignature: ")
    name, _, params = signature.partition("(")
    if name and name in answer - names:
        return "callable"
    first = params.split(",")[0].split(":")[0].split("=")[0].strip(" )")
    if mode.endswith("bound method") and first in answer - names:
        return "receiver"
    # A hint for choosing a rule, never a parser or an inference-time answer.
    tail = params.partition("*")[2]
    if any(part.strip().split(":")[0].strip(" )") in names - answer
           for part in tail.split(",")[1:]):
        return "keyword"
    if names and actual.casefold().strip(" ().") in ("", "none", "null", "[]"):
        return "missing"
    return kind


def patch_plan(cases, evidence, lost, incumbent, rejected, gains):
    counts = Counter(diagnose(c.question, c.answer, e["actual"])
                     for c, e in zip(cases, evidence) if c.key in lost)
    base = rejected if gains else incumbent
    for label in sorted(RULES, key=lambda x: -counts[x]):
        if counts[label] and RULES[label] not in base["guidance"]:
            return dict(category=label, counts=dict(counts),
                        anchor="rejected" if gains else "incumbent")
    return dict(category=None, counts=dict(counts), anchor=None)


def apply_patch(plan, incumbent, rejected):
    if not plan["category"]:
        raise ValueError("No unused repair rule")
    base = rejected if plan["anchor"] == "rejected" else incumbent
    guidance = (base["guidance"] + " " + RULES[plan["category"]]).strip()
    if len(guidance) > 700:
        raise ValueError("Repair exceeds guidance limit")
    return dict(guidance=guidance, verify=base["verify"])
