import json
from pathlib import Path

import pytest

from quantedge.experiments import log as L


def rec(
    i: int,
    split: str = "development",
    metric: float = 0.5,
    experiment: str = "momentum",
) -> dict:
    return {
        "timestamp_utc": f"2026-01-{i:02d}T00:00:00Z",
        "experiment": experiment,
        "split": split,
        "trial": i,
        "data_manifest_sha256": "a" * 64,
        "config_sha256": "b" * 64,
        "seed": 42,
        "params": {"lookback": 252},
        "metrics": {"net_sharpe": metric},
        "git_commit": "abc1234",
    }


def build(tmp_path: Path, n: int = 3) -> Path:
    p = tmp_path / "log.jsonl"
    for i in range(1, n + 1):
        L.append(p, rec(i, metric=0.1 * i))
    return p


def test_intact_chain_verifies(tmp_path):
    p = build(tmp_path)
    v = L.verify(p)
    assert v.ok and v.records == 3


def test_empty_log_is_intact(tmp_path):
    v = L.verify(tmp_path / "missing.jsonl")
    assert v.ok and v.records == 0


def test_edited_record_is_detected(tmp_path):
    p = build(tmp_path)
    lines = p.read_text(encoding="utf-8").splitlines()
    outer = json.loads(lines[1])
    outer["body"] = outer["body"].replace('"net_sharpe":0.2', '"net_sharpe":0.9')
    lines[1] = json.dumps(outer, separators=(",", ":"))
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    v = L.verify(p)
    assert not v.ok and v.first_bad_line == 2


def test_deleted_middle_record_breaks_link(tmp_path):
    p = build(tmp_path)
    lines = p.read_text(encoding="utf-8").splitlines()
    del lines[1]
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert not L.verify(p).ok


def test_removed_tail_needs_anchor(tmp_path):
    p = build(tmp_path)
    anchor = tmp_path / "HEAD.sha256"
    L.write_anchor(p, anchor)
    p.write_text(
        "\n".join(p.read_text(encoding="utf-8").splitlines()[:-1]) + "\n",
        encoding="utf-8",
    )
    assert L.verify(p).ok
    assert not L.verify(p, expected_head=L.read_anchor(anchor)).ok


@pytest.mark.parametrize(
    "mutate",
    [
        lambda r: r.pop("seed"),
        lambda r: r.update(split="train"),
        lambda r: r.update(experiment="Momentum!"),
        lambda r: r.update(trial=0),
        lambda r: r.update(trial=True),
        lambda r: r.update(data_manifest_sha256="xyz"),
        lambda r: r.update(metrics={"net_sharpe": float("nan")}),
        lambda r: r.update(timestamp_utc="2026-01-01T00:00:00"),
        lambda r: r.update(extra_field=1),
    ],
)
def test_invalid_records_are_rejected(tmp_path, mutate):
    r = rec(1)
    mutate(r)
    with pytest.raises(L.LogError):
        L.append(tmp_path / "log.jsonl", r)


def test_holdout_once_per_experiment(tmp_path):
    p = tmp_path / "log.jsonl"
    L.append_holdout(p, rec(1, split="holdout"))
    with pytest.raises(L.LogError):
        L.append_holdout(p, rec(2, split="holdout"))


def test_summary_and_next_trial(tmp_path):
    p = build(tmp_path, 3)
    assert L.summary(p)["total_trials"] == 3
    assert L.next_trial(p, "momentum") == 4
