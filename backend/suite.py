"""Local engineering benchmark, separate from the organiser's practice set."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json


@dataclass(frozen=True)
class Example:
    key: str
    family: str
    question: str
    answer: str
    critical: bool = False
    reserved: bool = False


def check_suite(cases):
    if not all(isinstance(c, Example) and all(isinstance(x, str) and x.strip()
               for x in (c.key, c.family, c.question, c.answer))
               and type(c.reserved) is bool and type(c.critical) is bool for c in cases):
        raise ValueError("Invalid example")
    for values in ([x.key for x in cases], [' '.join(x.question.casefold().split()) for x in cases]):
        if len(set(values)) != len(values):
            raise ValueError("Duplicate ID or question")
    dev = [c for c in cases if not c.reserved]
    hold = [c for c in cases if c.reserved]
    if not dev or not hold or {c.family for c in dev} & {c.family for c in hold}:
        raise ValueError("Require non-empty, disjoint development and reserved families")
    digest = sha256(json.dumps([asdict(c) for c in cases], sort_keys=True).encode()).hexdigest()
    return dev, hold, digest


def signature_suite():
    from workbench import CASES
    cases = []
    for c in CASES:
        mode = "bound method" if c.inputs["bound"] else "function"
        # The model sees only the signature, not test bodies, source paths or labels.
        import ast
        node = next(n for n in ast.parse(c.inputs["source"]).body
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
        question = f"Callable type: {mode}\nSignature: {node.name}({ast.unparse(node.args)})"
        cases.append(Example(c.name, c.family, question, c.expected, c.critical, c.reserved))
    return cases


TASK = ("List the required argument names a caller must supply, in declaration order. "
        "Output comma-separated names with a space after each comma. "
        "If there are no required arguments, output (none). No explanation.")
