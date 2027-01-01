from pathlib import Path

from quantedge.gitstate import head_commit, is_detached, status_porcelain


def test_gitstate_reads_real_repository(tmp_path):
    assert head_commit(Path(".")) != ""


def test_gitstatus_is_string(tmp_path):
    assert isinstance(status_porcelain(Path(".")), str)


def test_detached_is_boolean(tmp_path):
    assert isinstance(is_detached(Path(".")), bool)
