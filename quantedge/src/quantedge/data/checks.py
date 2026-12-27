from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def check_ticker(df: pd.DataFrame, ticker: str) -> dict:
    missing_prices = int((df["close"].isna() | (df["close"] <= 0)).sum())
    duplicate_dates = int(df.index.duplicated().sum())
    monotonic = bool(df.index.is_monotonic_increasing)
    zero_volume = int((df["volume"] <= 0).sum())
    pct = df["close"].pct_change().abs()
    jump_mask = pct > 0.25
    jumps = [{"date": str(date), "move": float(pct.loc[date])} for date in pct[jump_mask].index[:10]]
    repeated = df["close"].eq(df["close"].shift())
    stale_runs = int(repeated.sum())
    return {
        "ticker": ticker,
        "missing_or_nonpositive_prices": missing_prices,
        "duplicate_dates": duplicate_dates,
        "index_monotonic": monotonic,
        "zero_volume_days": zero_volume,
        "moves_over_25pct": len(jump_mask[jump_mask]),
        "move_examples": jumps,
        "identical_price_transitions": stale_runs,
    }


def write_checks_report(
    frames: dict[str, pd.DataFrame],
    output_dir: Path,
    run_date: str,
) -> Path:
    output_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    report = {
        ticker: check_ticker(df, ticker)
        for ticker, df in frames.items()
    }
    out = output_dir / f"data_checks_{run_date}.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return out
