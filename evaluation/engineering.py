"""Real API definitions, simulated edits and callers. No caller code executes."""

import inspect
import shutil
from base64 import b64decode

from requests.utils import unquote_header_value

from backend.contracts import compare


def audit():
    tests = [
        (
            shutil.copyfile,
            "src, dst, /, *, follow_symlinks=True",
            [
                ("copyfile(src=a, dst=b)", "breaking"),
                ("copyfile(a,b)", "compatible"),
                ("copyfile(a)", "already invalid"),
                ("copyfile(**paths)", "unknown"),
            ],
        ),
        (
            shutil.copyfileobj,
            "fdst, fsrc, length=0",
            [
                ("copyfileobj(stream,backup)", "review"),
                ("copyfileobj(fsrc=a,fdst=b)", "compatible"),
                ("copyfileobj(*pair)", "unknown"),
            ],
        ),
        (
            b64decode,
            "s, altchars=None, *, validate=False",
            [
                ("b64decode(payload,None,True)", "breaking"),
                ("b64decode(payload,validate=True)", "compatible"),
            ],
        ),
        (
            unquote_header_value,
            "value, is_filename=False, *, strict",
            [
                ("unquote_header_value(header)", "breaking"),
                ("unquote_header_value(header,strict=True)", "already invalid"),
            ],
        ),
        (
            shutil.move,
            "src,dst,copy_function=copy2,*,audit=None",
            [("move(src,dst)", "compatible")],
        ),
    ]
    rows = []
    for fn, args, calls in tests:
        name = fn.__name__
        new = f"def {name}({args}): pass"
        for source, expected in calls:
            (row,) = compare(
                inspect.getsource(fn), new, {"simulated_client.py": source}, name
            )
            rows.append(
                dict(
                    module=fn.__module__,
                    proposal=new,
                    caller=source,
                    expected=expected,
                    **row,
                )
            )
    return rows
