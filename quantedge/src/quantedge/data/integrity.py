import hashlib
import json
from pathlib import Path

import pandas as pd


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def write_manifest(raw_dir: Path) -> Path:
    entries = [
        {"file": p.name, "sha256": sha256_file(p)}
        for p in sorted(raw_dir.glob("*.parquet"))
    ]
    manifest = raw_dir / "manifest.json"
    manifest.write_text(json.dumps(entries, indent=2), encoding="utf-8")
    return manifest


def load_verified(path: Path, manifest: Path) -> pd.DataFrame:
    entries = json.loads(manifest.read_text(encoding="utf-8"))
    expected = {entry["file"]: entry["sha256"] for entry in entries}
    if path.name not in expected:
        raise ValueError(f"{path.name} is not in the manifest; re-run write_manifest")
    actual = sha256_file(path)
    if actual != expected[path.name]:
        raise ValueError(f"{path.name} changed since it was recorded; refusing to load")
    return pd.read_parquet(path)
