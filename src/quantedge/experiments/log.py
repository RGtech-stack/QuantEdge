from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

GENESIS = "0" * 64
SPLITS = ("development", "holdout")
REQUIRED_FIELDS = frozenset(
    {
        "timestamp_utc",
        "experiment",
        "split",
        "trial",
        "data_manifest_sha256",
        "config_sha256",
        "seed",
        "params",
        "metrics",
        "git_commit",
    }
)
_NAME_RE = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
_SHA256_RE = re.compile(r"[0-9a-f]{64}")
_COMMIT_RE = re.compile(r"[0-9a-f]{7,40}|unknown")


class LogError(ValueError):
    """Invalid record or an attempt to extend/read a broken log."""


@dataclass(frozen=True)
class Verification:
    ok: bool
    records: int
    first_bad_line: int | None
    reason: str
    head: str


def _canon(obj: Any) -> str:
    try:
        return json.dumps(
            obj,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise LogError(f"value cannot be recorded as strict JSON: {exc}") from exc


def _digest(prev: str, body: str) -> str:
    return hashlib.sha256((prev + body).encode("utf-8")).hexdigest()


def validate_record(rec: Any) -> dict[str, Any]:
    if not isinstance(rec, dict):
        raise LogError("record must be an object")
    keys = set(rec)
    if keys != REQUIRED_FIELDS:
        raise LogError(
            f"fields wrong: missing={sorted(REQUIRED_FIELDS - keys)} unknown={sorted(keys - REQUIRED_FIELDS)}"
        )
    if not isinstance(rec["experiment"], str) or not _NAME_RE.fullmatch(
        rec["experiment"]
    ):
        raise LogError(
            "experiment must be lowercase letters, digits, '-' or '_' (max 64 chars)"
        )
    if rec["split"] not in SPLITS:
        raise LogError(f"split must be one of {SPLITS}")
    if type(rec["trial"]) is not int or rec["trial"] < 1:
        raise LogError("trial must be an integer >= 1")
    for key in ("data_manifest_sha256", "config_sha256"):
        value = rec[key]
        if not isinstance(value, str) or not _SHA256_RE.fullmatch(value):
            raise LogError(f"{key} must be a 64-character lowercase hex SHA-256")
    if type(rec["seed"]) is not int:
        raise LogError("seed must be an integer")
    if not isinstance(rec["params"], dict) or not isinstance(rec["metrics"], dict):
        raise LogError("params and metrics must be objects")
    if not isinstance(rec["git_commit"], str) or not _COMMIT_RE.fullmatch(
        rec["git_commit"]
    ):
        raise LogError("git_commit must be a hex commit id or 'unknown'")
    ts = rec["timestamp_utc"]
    if not isinstance(ts, str) or not ts.endswith("Z"):
        raise LogError("timestamp_utc must be an ISO-8601 UTC time ending in Z")
    try:
        parsed = datetime.fromisoformat(ts)
    except ValueError as exc:
        raise LogError("timestamp_utc is not a valid time") from exc
    offset = parsed.utcoffset()
    if offset is None or offset.total_seconds() != 0:
        raise LogError("timestamp_utc must be UTC")
    _canon(rec)
    return rec


def _read_lines(path: Path) -> list[str]:
    if not path.exists():
        return []
    return path.read_text(encoding="utf-8").splitlines()


def _broken(intact: int, line: int | None, reason: str, head: str) -> Verification:
    return Verification(False, intact, line, reason, head)


def verify(path: Path, expected_head: str | None = None) -> Verification:
    lines = _read_lines(path)
    prev = GENESIS
    for lineno, raw in enumerate(lines, start=1):
        if not raw.strip():
            return _broken(lineno - 1, lineno, "blank line", prev)
        try:
            outer = json.loads(raw)
        except json.JSONDecodeError:
            return _broken(
                lineno - 1,
                lineno,
                "line is not valid JSON (possibly a crash during write)",
                prev,
            )
        if not isinstance(outer, dict) or set(outer) != {"body", "prev", "hash"}:
            return _broken(lineno - 1, lineno, "line has the wrong structure", prev)
        if outer["prev"] != prev:
            return _broken(
                lineno - 1,
                lineno,
                "link to previous record is broken (record deleted, inserted or reordered)",
                prev,
            )
        if (
            not isinstance(outer["body"], str)
            or _digest(prev, outer["body"]) != outer["hash"]
        ):
            return _broken(
                lineno - 1,
                lineno,
                "record content does not match its hash (edited)",
                prev,
            )
        try:
            body = json.loads(outer["body"])
            validate_record(body)
        except (json.JSONDecodeError, LogError, TypeError):
            return _broken(lineno - 1, lineno, "record body is invalid", prev)
        if _canon(body) != outer["body"]:
            return _broken(
                lineno - 1, lineno, "record body is not in canonical form", prev
            )
        prev = outer["hash"]
    if expected_head is not None and prev != expected_head:
        return _broken(
            len(lines),
            None,
            "head does not match the anchor (records removed from the end, or appended without updating the anchor)",
            prev,
        )
    return Verification(True, len(lines), None, "intact", prev)


def append(path: Path, record: Any) -> str:
    rec = validate_record(record)
    before = verify(path)
    if not before.ok:
        raise LogError(
            f"refusing to append: {before.reason} (line {before.first_bad_line})"
        )
    body = _canon(rec)
    new_hash = _digest(before.head, body)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    line = json.dumps(
        {"body": body, "prev": before.head, "hash": new_hash}, separators=(",", ":")
    )
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as f:
        f.write(line + "\n")
        f.flush()
        os.fsync(f.fileno())
    return new_hash


def load_records(path: Path) -> list[dict[str, Any]]:
    v = verify(path)
    if not v.ok:
        raise LogError(f"log is not intact: {v.reason} (line {v.first_bad_line})")
    return [json.loads(json.loads(line)["body"]) for line in _read_lines(path)]


def next_trial(path: Path, experiment: str) -> int:
    recs = load_records(path)
    return 1 + max(
        (r["trial"] for r in recs if r["experiment"] == experiment), default=0
    )


def assert_holdout_available(path: Path, experiment: str) -> None:
    for record in load_records(path):
        if record["experiment"] == experiment and record["split"] == "holdout":
            raise LogError(
                f"holdout for '{experiment}' was already evaluated; "
                "it may be read only once"
            )


def append_holdout(path: Path, record: Any) -> str:
    rec = validate_record(record)
    if rec["split"] != "holdout":
        raise LogError("append_holdout is only for split='holdout'")
    for existing in load_records(path):
        if (
            existing["experiment"] == rec["experiment"]
            and existing["split"] == "holdout"
        ):
            raise LogError(f"holdout for '{rec['experiment']}' was already evaluated")
    return append(path, rec)


def write_anchor(log_path: Path, anchor_path: Path) -> str:
    v = verify(log_path)
    if not v.ok:
        raise LogError(f"cannot anchor a broken log: {v.reason}")
    anchor_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    anchor_path.write_text(v.head + "\n", encoding="utf-8")
    return v.head


def read_anchor(anchor_path: Path) -> str | None:
    if not anchor_path.exists():
        return None
    value = anchor_path.read_text(encoding="utf-8").strip()
    if not _SHA256_RE.fullmatch(value):
        raise LogError("anchor file is malformed")
    return value


def summary(path: Path) -> dict[str, Any]:
    per_experiment: dict[str, dict[str, int]] = {}
    recs = load_records(path)
    for r in recs:
        counts = per_experiment.setdefault(
            r["experiment"], {"development": 0, "holdout": 0}
        )
        counts[r["split"]] += 1
    return {"total_trials": len(recs), "per_experiment": per_experiment}


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def read_git_commit(root: Path) -> str:
    head = root / ".git" / "HEAD"
    if not head.is_file():
        return "unknown"
    text = head.read_text(encoding="utf-8").strip()
    if text.startswith("ref: "):
        ref = root / ".git" / text[5:]
        if not ref.is_file():
            return "unknown"
        text = ref.read_text(encoding="utf-8").strip()
    return text[:12] if re.fullmatch(r"[0-9a-f]{40}", text) else "unknown"


def build_record(
    *,
    root: Path,
    experiment: str,
    split: str,
    trial: int,
    data_manifest: Path,
    config: Path,
    seed: int,
    params: dict[str, Any],
    metrics: dict[str, Any],
) -> dict[str, Any]:
    return {
        "timestamp_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "experiment": experiment,
        "split": split,
        "trial": trial,
        "data_manifest_sha256": file_sha256(data_manifest),
        "config_sha256": file_sha256(config),
        "seed": seed,
        "params": params,
        "metrics": metrics,
        "git_commit": read_git_commit(root),
    }
