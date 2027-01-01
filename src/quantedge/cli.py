from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd
import yaml

from quantedge.config import CostConfig, PreRegistration, Universe
from quantedge.data import download as data_download
from quantedge.data.integrity import verify_manifest
from quantedge.experiments import log as explog
from quantedge.gitstate import (
    head_commit,
    is_detached,
    status_porcelain,
    tag_points_at,
)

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


def _yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        value = yaml.safe_load(f)
    return value if isinstance(value, dict) else {}


def _blank_field(path: Path, field: str) -> bool:
    value = _yaml(path).get(field)
    return value is None or value == "" or value == []


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def cmd_download(args: argparse.Namespace) -> int:
    universe_path = Path("config/universe.yaml")
    universe_data = _yaml(universe_path)
    selection_date = universe_data.get("selection_date")
    if not selection_date:
        print(
            f"refused: {universe_path}: selection_date is blank",
            file=sys.stderr,
        )
        return 2
    universe = Universe.model_validate(universe_data)
    if not universe.items:
        print(
            f"refused: {universe_path}: items is blank",
            file=sys.stderr,
        )
        return 2

    failures: list[str] = []
    for item in universe.items:
        try:
            data_download.download_one(
                item.ticker,
                date.fromisoformat(args.start),
                date.fromisoformat(args.end),
                date.today(),
            )
        except (RuntimeError, ValueError, OSError) as exc:
            failures.append(f"{item.ticker}: {exc}")
    try:
        data_download.download_one(
            "^NSEI",
            date.fromisoformat(args.start),
            date.fromisoformat(args.end),
            date.today(),
        )
    except (RuntimeError, ValueError, OSError) as exc:
        failures.append(f"^NSEI: {exc}")
    raw_dir = Path("data/raw")
    manifest = raw_dir / "manifest.json"
    if failures:
        print("failed tickers:", file=sys.stderr)
        for failure in failures:
            print(f"  {failure}", file=sys.stderr)
        return 1
    from quantedge.data.integrity import write_manifest

    write_manifest(raw_dir)
    print(f"manifest written to {manifest}")
    return 0


def cmd_verify_data(args: argparse.Namespace) -> int:
    raw_dir = Path("data/raw")
    manifest = raw_dir / "manifest.json"
    problems = verify_manifest(manifest, raw_dir)
    if problems:
        for problem in problems:
            print(f"problem: {problem}", file=sys.stderr)
        return 1
    print("data manifest intact")
    return 0


def cmd_quality_check(args: argparse.Namespace) -> int:
    raw_dir = Path("data/raw")
    manifest = raw_dir / "manifest.json"
    problems = verify_manifest(manifest, raw_dir)
    if problems:
        for problem in problems:
            print(f"problem: {problem}", file=sys.stderr)
        return 1

    import json

    entries = json.loads(manifest.read_text(encoding="utf-8"))
    from quantedge.data.checks import check_ticker

    report: dict[str, dict] = {}
    unresolved: list[str] = []
    for entry in entries:
        path = raw_dir / entry["file"]
        frame = pd.read_parquet(path)
        ticker = path.name
        check = check_ticker(frame, ticker)
        report[ticker] = check
        for flag_type in (
            "missing_or_nonpositive_prices",
            "duplicate_dates",
            "moves_over_25pct",
        ):
            if check.get(flag_type) and flag_type == "moves_over_25pct":
                for example in check["move_examples"]:
                    flag_id = f"{ticker}|{example['date']}|{flag_type}"
                    unresolved.append(flag_id)

    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    report_dir = Path("reports")
    report_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    report_path = report_dir / f"data_checks_{timestamp}.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    notes = Path("docs/DATA_NOTES.md")
    notes_text = notes.read_text(encoding="utf-8") if notes.exists() else ""
    decided: set[str] = set()
    heading_re = re.compile(r"^### (.+)$", re.MULTILINE)
    for match in heading_re.finditer(notes_text):
        flag_id = match.group(1).strip()
        section = notes_text[match.end() :]
        next_heading = re.search(r"^### ", section, re.MULTILINE)
        section = section[: next_heading.start()] if next_heading else section
        if re.search(
            r"^- Decision: (keep|correct|exclude)\s*$",
            section,
            re.MULTILINE,
        ) and re.search(r"^- Reason: \S.+$", section, re.MULTILINE):
            decided.add(flag_id)
    unresolved = [flag_id for flag_id in unresolved if flag_id not in decided]
    if unresolved:
        print("unresolved data flags:", file=sys.stderr)
        for flag_id in unresolved:
            print(f"  {flag_id}", file=sys.stderr)
        return 1
    print(f"quality report written to {report_path}")
    return 0


def _required_preregistration() -> tuple[PreRegistration, dict]:
    path = Path("config/preregistration.yaml")
    data = _yaml(path)
    if not data:
        raise ValueError(f"{path}: file is missing or empty")
    for field in (
        "benchmark_basis",
        "slippage_bps",
        "stamp_duty_state",
        "portfolio_capital_inr",
        "trial_budget",
    ):
        if field not in data or data[field] in (None, "", []):
            raise ValueError(f"{path}: {field} is blank")
    return PreRegistration.model_validate(data), data


def _verified_costs() -> CostConfig:
    path = Path("config/costs_india.yaml")
    data = _yaml(path)
    for field in ("as_of", "gst", "buy", "sell"):
        if field not in data or data[field] in (None, "", []):
            raise ValueError(f"{path}: {field} is blank")
    return CostConfig.model_validate(data)


def cmd_benchmark(args: argparse.Namespace) -> int:
    del args
    print(
        "refused: benchmark execution is not implemented until real data and verified costs are present",
        file=sys.stderr,
    )
    return 2


def cmd_run_experiment(args: argparse.Namespace) -> int:
    if args.split != "development":
        print(
            "refused: run-experiment accepts split='development' only",
            file=sys.stderr,
        )
        return 2
    config_path = Path(args.config)
    if not config_path.is_file():
        print(f"refused: missing experiment config: {config_path}", file=sys.stderr)
        return 2
    data = _yaml(config_path)
    prereg_path = Path("config/preregistration.yaml")
    prereg = _yaml(prereg_path)
    expected = data.get("preregistration_sha256")
    if not expected:
        print(
            f"refused: {config_path}: preregistration_sha256 is blank",
            file=sys.stderr,
        )
        return 2
    actual = _sha256(prereg_path)
    if expected != actual:
        print(
            f"refused: preregistration_sha256 mismatch: expected {expected}, got {actual}",
            file=sys.stderr,
        )
        return 2
    try:
        prereg_model = PreRegistration.model_validate(prereg)
    except ValueError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    family = data.get("family")
    if family not in ("linear", "lightgbm"):
        print(
            f"refused: {config_path}: family must be linear or lightgbm",
            file=sys.stderr,
        )
        return 2
    if family == "lightgbm":
        print(
            "refused: LightGBM runner is not implemented in this phase",
            file=sys.stderr,
        )
        return 2
    params = data.get("model", {}).get("params")
    grid = prereg_model.grid_linear
    if params not in grid:
        print(
            f"refused: {config_path}: params are not in pre-registered grid_linear",
            file=sys.stderr,
        )
        return 2
    family_budget = prereg_model.trial_budget.get("linear")
    if family_budget is None:
        print(
            "refused: config/preregistration.yaml: trial_budget.linear is blank",
            file=sys.stderr,
        )
        return 2
    log_path = Path("experiments/log.jsonl")
    experiment = str(data.get("name", "linear"))
    trial_count = sum(
        1
        for record in explog.load_records(log_path)
        if record["experiment"] == experiment and record["split"] == "development"
    )
    if trial_count >= family_budget:
        print(
            f"refused: linear trial budget exceeded ({trial_count}/{family_budget})",
            file=sys.stderr,
        )
        return 2
    print(
        "refused: real linear run is blocked until verified data and costs are present",
        file=sys.stderr,
    )
    return 2


def cmd_holdout(args: argparse.Namespace) -> int:
    frozen_path = Path(args.frozen)
    if not frozen_path.is_file():
        print(f"refused: frozen config missing: {frozen_path}", file=sys.stderr)
        return 2
    frozen = _yaml(frozen_path)
    required = (
        "experiment_config",
        "config_sha256",
        "preregistration_sha256",
        "code_commit",
        "freeze_tag",
        "frozen_on",
    )
    for field in required:
        if field not in frozen or frozen[field] in (None, ""):
            print(f"refused: {frozen_path}: {field} is blank", file=sys.stderr)
            return 2

    experiment_path = Path(frozen["experiment_config"])
    if not experiment_path.is_file():
        print(
            f"refused: experiment config missing: {experiment_path}",
            file=sys.stderr,
        )
        return 2
    if _sha256(experiment_path) != frozen["config_sha256"]:
        print("refused: experiment config SHA-256 mismatch", file=sys.stderr)
        return 2
    prereg_path = Path("config/preregistration.yaml")
    if _sha256(prereg_path) != frozen["preregistration_sha256"]:
        print("refused: pre-registration SHA-256 mismatch", file=sys.stderr)
        return 2

    root = Path(".")
    head = head_commit(root)
    if not is_detached(root):
        print("refused: git HEAD is not detached", file=sys.stderr)
        return 2
    if head != frozen["code_commit"]:
        print(
            f"refused: HEAD {head} does not equal frozen commit "
            f"{frozen['code_commit']}",
            file=sys.stderr,
        )
        return 2
    if not tag_points_at(root, frozen["freeze_tag"], frozen["code_commit"]):
        print(
            f"refused: freeze tag {frozen['freeze_tag']} does not point at "
            f"{frozen['code_commit']}",
            file=sys.stderr,
        )
        return 2
    if status_porcelain(root):
        print("refused: working tree has changes", file=sys.stderr)
        return 2

    experiment = str(_yaml(experiment_path).get("name", "linear"))
    try:
        explog.assert_holdout_available(
            Path("experiments/log.jsonl"),
            experiment,
        )
    except explog.LogError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    print(
        "refused: holdout execution is blocked until the frozen run is implemented",
        file=sys.stderr,
    )
    return 2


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
    sp = sub.add_parser("download", help="download and cache the configured universe")
    sp.add_argument("--start", required=True)
    sp.add_argument("--end", required=True)
    sp.set_defaults(func=cmd_download)
    sp = sub.add_parser(
        "verify-data", help="verify cached data against manifest hashes"
    )
    sp.set_defaults(func=cmd_verify_data)
    sp = sub.add_parser("quality-check", help="run data quality checks")
    sp.set_defaults(func=cmd_quality_check)
    sp = sub.add_parser("benchmark", help="run a development benchmark")
    sp.add_argument(
        "--name",
        required=True,
        choices=("buy-hold-index", "equal-weight-monthly", "cash"),
    )
    sp.set_defaults(func=cmd_benchmark)
    sp = sub.add_parser(
        "run-experiment",
        help="run a pre-registered development experiment",
    )
    sp.add_argument("--config", required=True)
    sp.add_argument("--split", required=True)
    sp.set_defaults(func=cmd_run_experiment)
    sp = sub.add_parser("holdout", help="run the frozen holdout")
    sp.add_argument("--frozen", required=True)
    sp.set_defaults(func=cmd_holdout)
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
