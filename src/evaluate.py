"""Run AFTER the next trading day's close: compares predictions.csv vs actual."""
import os, pandas as pd, yfinance as yf
DATA = os.path.join(os.path.dirname(__file__), "..", "data")
pred = pd.read_csv(os.path.join(DATA,"predictions.csv"))
rows = []
for r in pred.itertuples():
    df = yf.download(r.ticker, start=r.as_of, period="5d", progress=False, auto_adjust=True)
    if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
    df = df.reset_index()
    nxt = df[pd.to_datetime(df["Date"]).dt.date > pd.to_datetime(r.as_of).date()]
    if nxt.empty: rows.append((r.ticker, r.as_of, r.pred_direction, "no data yet", None)); continue
    actual = "Up" if nxt.iloc[0]["Close"] > r.last_close else "Down"
    rows.append((r.ticker, r.as_of, r.pred_direction, actual, r.pred_direction == actual))
res = pd.DataFrame(rows, columns=["ticker","as_of","predicted","actual","correct"])
print(res.to_string())
done = res.dropna(subset=["correct"])
if len(done): print("directional accuracy:", round(done.correct.mean(), 3))
