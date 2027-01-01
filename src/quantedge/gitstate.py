from __future__ import annotations

import subprocess
from pathlib import Path


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
        shell=False,
    ).stdout.strip()


def head_commit(root: Path) -> str:
    return _git(root, "rev-parse", "HEAD")


def is_detached(root: Path) -> bool:
    result = subprocess.run(
        ["git", "symbolic-ref", "-q", "HEAD"],
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
        shell=False,
    )
    return result.returncode != 0


def status_porcelain(root: Path) -> str:
    return _git(root, "status", "--porcelain")


def tag_points_at(root: Path, tag: str, commit: str) -> bool:
    tag_commit = _git(root, "rev-list", "-n", "1", tag)
    return tag_commit == commit
