"""Fetch 2 years of daily bars per ticker via yfinance -> data/prices.csv"""
import os, yfinance as yf, pandas as pd
from config import ASSETS

OUT = os.path.join(os.path.dirname(__file__), "..", "data", "prices.csv")
rows = []
for t in ASSETS:
    df = yf.download(t, period="2y", interval="1d", progress=False, auto_adjust=True)
    if df.empty:
        print("NO DATA", t); continue
    if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
    df = df.reset_index(); df["ticker"] = t
    rows.append(df[["ticker","Date","Open","High","Low","Close","Volume"]])
    print(t, len(df))
out = pd.concat(rows)
out.to_csv(OUT, index=False)
print("saved", OUT, len(out))
