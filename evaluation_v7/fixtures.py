"""Public roots: signature, required names, paired keyword. No target execution."""

import ast

from evaluation_v5.run import v4

DEV = {
    "function": [
        ("open_shard(self, shard_id: int, *, eager=False)", "self, shard_id", "owner"),
        ("cast_frame(cls, frame: bytes, /, codec=None)", "cls, frame", "scheme"),
        ("enqueue_many(*jobs, lane, wait=None, **metadata)", "lane", "deadline"),
        ("is_ready(ready=None, *, ttl=1)", "(none)", "probe"),
        ("trace_span(span, *links, tags=None, **attrs)", "span", "parent"),
        ("pack_blob(blob: bytes, /, limit: int=64, *, salt)", "blob, salt", "nonce"),
        ("checkpoint(path_hint=None, *, write, mode='a')", "write", "epoch"),
        (
            "rename_key(key, new_key, *aliases, overwrite=False)",
            "key, new_key",
            "bucket",
        ),
        ("make_window(bounds=(1, (3, 5)), *, pad=None)", "(none)", "stride"),
        ("parse_line(line: str, sep=',', /, **options)", "line", "escape"),
        (
            "encode_packet(encode_packet, version=1, *, dest)",
            "encode_packet, dest",
            "header",
        ),
        ("flush_queue(*buffers, **settings)", "(none)", "partition"),
    ],
    "bound": [
        ("lookup_entry(store, entry_id, /, default=None)", "entry_id", "scope"),
        ("set_axis(plot, axis: str, *ticks, units=None)", "axis", "scale"),
        ("fetch_page(self, page=None, *, cursor, size=25)", "cursor", "tenant"),
        ("start_job(worker, /, *steps, env, **flags)", "env", "queue"),
        (
            "lock_range(handle, start: int, stop: int, *, shared=False)",
            "start, stop",
            "lease",
        ),
        ("rotate_secret(vault, secret=None, **settings)", "(none)", "region"),
        (
            "verify_digest(cls, digest: bytes, /, key=None, *, algorithm)",
            "digest, algorithm",
            "issuer",
        ),
        ("append_event(bus, event, *attachments, urgent=False)", "event", "channel"),
        ("get_policy(this, *, defaults=(None, (0, 2)))", "(none)", "revision"),
        ("to_record(model, /, *fields, **opts)", "(none)", "format_id"),
        ("map_tile(canvas, tile, *, origin=(0, 0), layer)", "tile, layer", "zoom"),
        ("commit_batch(txn, commit_batch, dry_run=None)", "commit_batch", "batch_id"),
    ],
}
VALIDATION = {
    "function": [
        ("render_card(cls, card: str, /, style=None)", "cls, card", "theme"),
        ("reduce_rows(*rows, reducer, seed=None)", "reducer", "group_by"),
        ("fit_curve(weights=(1, 2), **params)", "(none)", "degree"),
        (
            "resolve_alias(alias, *, cache=True, namespace)",
            "alias, namespace",
            "version_id",
        ),
    ],
    "bound": [
        ("sync_index(indexer, /, *items, retries=0, **hints)", "(none)", "target"),
        ("save_chart(fig, title: str, *, dpi=None)", "title", "palette"),
        ("draw_arc(brush, radius, *, center=(1, 2), angle)", "radius, angle", "stroke"),
        ("bind_port(sock, bind_port, /, host=None)", "bind_port", "family"),
    ],
}


def cases(roots):
    rows = []
    for kind, group in roots.items():
        for sig, answer, key in group:
            node = ast.parse("def " + sig + ": pass").body[0]
            args = node.args
            for variant in ("original", "optional", "required"):
                if variant == "optional":
                    args.kwonlyargs.append(ast.arg(arg=key))
                    args.kw_defaults.append(ast.Constant(None))
                if variant == "required":
                    args.kw_defaults[-1] = None
                    answer = key if answer == "(none)" else answer + ", " + key
                header = v4.BOUND if kind == "bound" else v4.FUNCTION
                rows.append(
                    {
                        "root": node.name,
                        "variant": variant,
                        "kind": kind,
                        "question": header + node.name + "(" + ast.unparse(args) + ")",
                        "expected": answer,
                    }
                )
    return rows
