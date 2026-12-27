from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from quantedge.data.download import download_one
from quantedge.data.integrity import load_verified, write_manifest
from quantedge.data.paths import raw_path


def test_modified_parquet_is_refused(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    out = raw_path("RELIANCE.NS", "2026-01-01")
    pd.DataFrame({"close": [100.0]}).to_parquet(out)
    manifest = write_manifest(out.parent)
    out.write_bytes(out.read_bytes() + b"x")
    with pytest.raises(ValueError, match="changed"):
        load_verified(out, manifest)


def test_empty_download_raises(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "quantedge.data.download.yf.download", lambda *args, **kwargs: pd.DataFrame()
    )
    with pytest.raises(RuntimeError, match="no data"):
        download_one(
            "RELIANCE.NS", date(2020, 1, 1), date(2020, 2, 1), date(2026, 1, 1)
        )
