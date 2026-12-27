from datetime import date
from pathlib import Path

import pandas as pd
import yfinance as yf

from quantedge.data.paths import raw_path


def download_one(ticker: str, start: date, end: date, today: date) -> Path:
    out = raw_path(ticker, today.isoformat())
    if out.exists():
        return out
    df = yf.download(
        ticker,
        start=start.isoformat(),
        end=end.isoformat(),
        auto_adjust=True,
        progress=False,
        actions=False,
    )
    if df is None or df.empty:
        raise RuntimeError(f"no data returned for {ticker}")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df[["Open", "High", "Low", "Close", "Volume"]].rename(columns=str.lower)
    df.index = pd.to_datetime(df.index).tz_localize(None)
    df.index.name = "date"
    out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    df.to_parquet(out)
    return out
