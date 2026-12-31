"""Static call compatibility. Parse source only, never load or run the target."""
import ast
from inspect import Parameter as P, Signature


def contract(node, bound=False):
    a = node.args
    positional = a.posonlyargs + a.args
    required = len(positional) - len(a.defaults)
    params = []
    for i, arg in enumerate(positional):
        if bound and i == 0:
            continue
        kind = P.POSITIONAL_ONLY if i < len(a.posonlyargs) else P.POSITIONAL_OR_KEYWORD
        params.append(P(arg.arg, kind, default=P.empty if i < required else None))
    if bound and not positional and not a.vararg:
        raise ValueError("No bound receiver")
    if a.vararg:
        params.append(P(a.vararg.arg, P.VAR_POSITIONAL))
    for arg, default in zip(a.kwonlyargs, a.kw_defaults):
        params.append(P(arg.arg, P.KEYWORD_ONLY, default=P.empty if default is None else None))
    if a.kwarg:
        params.append(P(a.kwarg.arg, P.VAR_KEYWORD))
    return Signature(params)


def verify(question, prediction):
    """Optional internal tool, deliberately independent of stored labels."""
    mode, text = question.split("\nSignature: ", 1)
    if mode not in ("Callable type: bound method", "Callable type: function") or len(text)>8192:
        raise ValueError("Unsupported input")
    module = ast.parse("def " + text + ": pass")
    if len(module.body)!=1 or not isinstance(module.body[0], ast.FunctionDef):
        raise ValueError("Expected one signature")
    sig = contract(module.body[0], mode.endswith("bound method"))
    names = [p.name for p in sig.parameters.values()
             if p.default is P.empty and p.kind not in (P.VAR_POSITIONAL, P.VAR_KEYWORD)]
    required = ", ".join(names) or "(none)"
    return prediction if required == prediction else required


def compare(old, new, callers, symbol):
    """Audit unqualified direct calls only. Caller keys are source file names."""
    def definition(source):
        matches = [n for n in ast.parse(source).body
                   if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==symbol]
        if len(matches)!=1 or matches[0].decorator_list:
            raise ValueError("Need one undecorated top-level definition")
        return contract(matches[0])
    before, after = map(definition, (old,new))
    results = []
    for path, source in sorted(callers.items()):
        for call in ast.walk(ast.parse(source)):
            if not isinstance(call, ast.Call) or not isinstance(call.func,ast.Name) or call.func.id!=symbol:
                continue
            row = dict(path=path, line=call.lineno, symbol=symbol)
            results.append(row)
            if any(isinstance(v,ast.Starred) for v in call.args) or any(k.arg is None for k in call.keywords):
                row.update(status="unknown", reason="dynamic argument expansion")
                continue
            args = [object() for _ in call.args]
            kwargs = {k.arg:object() for k in call.keywords}
            try:
                original = before.bind(*args, **kwargs)
            except TypeError as e:
                row.update(status="already invalid",reason=str(e))
                continue
            try:
                revised = after.bind(*args, **kwargs)
            except TypeError as e:
                row.update(status="breaking", reason=str(e))
            else:
                changed = original.arguments != revised.arguments
                row.update(status="review" if changed else "compatible",
                           reason="argument binding changed" if changed else "same explicit bindings")
    return results


if __name__ == "__main__":
    import argparse, json
    from pathlib import Path
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("symbol")
    p.add_argument("old",type=Path)
    p.add_argument("new",type=Path)
    p.add_argument("callers",nargs="+",type=Path)
    opts=p.parse_args()
    print(json.dumps(compare(opts.old.read_text(),opts.new.read_text(),
          {str(f):f.read_text() for f in opts.callers},opts.symbol),indent=2))
