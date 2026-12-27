from pathlib import Path

ALLOWED_TICKERS = frozenset(
    {
        "RELIANCE.NS",
        "TCS.NS",
        "HDFCBANK.NS",
        "ICICIBANK.NS",
        "INFY.NS",
        "BHARTIARTL.NS",
        "ITC.NS",
        "SBIN.NS",
        "LT.NS",
        "HINDUNILVR.NS",
        "^NSEI",
    }
)


def raw_path(ticker: str, date_tag: str, root: Path = Path("data/raw")) -> Path:
    if ticker not in ALLOWED_TICKERS:
        raise ValueError(f"ticker is not in the allowlist: {ticker}")
    safe_name = ticker.replace("^", "_")
    out = (root / f"{safe_name}_{date_tag}.parquet").resolve()
    if root.resolve() not in out.parents:
        raise ValueError("output path escaped the raw data directory")
    out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    return out
