import argparse

from quantedge.cli import cmd_download, cmd_quality_check, cmd_run_experiment


def test_download_refuses_blank_selection_date(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "universe.yaml").write_text(
        "selection_date:\nitems: []\n",
        encoding="utf-8",
    )
    args = argparse.Namespace(start="2015-06-01", end="2025-12-31")
    assert cmd_download(args) == 2


def test_quality_check_requires_manifest(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert cmd_quality_check(argparse.Namespace()) != 0


def test_run_experiment_requires_development_split(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    args = argparse.Namespace(config="config/experiments/linear.yaml", split="holdout")
    assert cmd_run_experiment(args) == 2
