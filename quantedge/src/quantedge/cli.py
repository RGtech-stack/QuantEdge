from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from quantedge.experiments import log as explog

DEFAULT_LOG = Path("experiments/log.jsonl")
DEFAULT_ANCHOR = Path("experiments/HEAD.sha256")


def cmd_verify_log(args: argparse.Namespace) -> int:
    v = explog.verify(args.log)
    if not v.ok:
        print(
            f"BROKEN after {v.records} intact record(s), line {v.first_bad_line}: {v.reason}"
        )
        return 1
    anchor = explog.read_anchor(args.anchor)
    if anchor is None:
        print(f"chain intact: {v.records} records. No anchor file")
        return 0
    anchored = explog.verify(args.log, expected_head=anchor)
    if not anchored.ok:
        print(f"BROKEN: {anchored.reason}")
        return 1
    print(f"intact: {v.records} records, head matches the committed anchor")
    return 0


def cmd_write_anchor(args: argparse.Namespace) -> int:
    head = explog.write_anchor(args.log, args.anchor)
    print(f"anchor written to {args.anchor} (head {head[:12]}...). Commit this file.")
    return 0


def cmd_summary(args: argparse.Namespace) -> int:
    print(json.dumps(explog.summary(args.log), indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="quantedge", description="QuantEdge research tools"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sp = sub.add_parser("verify-log", help="check the experiment log chain and anchor")
    sp.add_argument("--log", type=Path, default=DEFAULT_LOG)
    sp.add_argument("--anchor", type=Path, default=DEFAULT_ANCHOR)
    sp.set_defaults(func=cmd_verify_log)
    sp = sub.add_parser("write-anchor", help="record the current log head")
    sp.add_argument("--log", type=Path, default=DEFAULT_LOG)
    sp.add_argument("--anchor", type=Path, default=DEFAULT_ANCHOR)
    sp.set_defaults(func=cmd_write_anchor)
    sp = sub.add_parser("summary", help="count trials per experiment and split")
    sp.add_argument("--log", type=Path, default=DEFAULT_LOG)
    sp.set_defaults(func=cmd_summary)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except explog.LogError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
