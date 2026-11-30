"""Levels, signals, model and predictions -> data/panel.csv, data/predictions.csv"""
import os, numpy as np, pandas as pd
from config import ASSETS

DATA = os.path.join(os.path.dirname(__file__), "..", "data")

def build_panel():
    posts = pd.read_csv(os.path.join(DATA, "posts.csv"), parse_dates=["ts","day"])
    prices = pd.read_csv(os.path.join(DATA, "prices.csv"), parse_dates=["Date"])
    prices["day"] = prices["Date"].dt.normalize()
    agg = posts.groupby(["ticker","day"]).apply(lambda g: pd.Series({
        "sentiment": np.average(g["score"], weights=g["weight"]),
        "mentions": len(g), "engagement": g["engagement"].sum()}), include_groups=False).reset_index()
    p = prices.sort_values(["ticker","day"]).copy()
    p["ret"] = p.groupby("ticker")["Close"].pct_change()
    p["ret_lag1"] = p.groupby("ticker")["ret"].shift(1)
    p["ma20"] = p.groupby("ticker")["Close"].transform(lambda s: s.rolling(20).mean())
    p["hi20"] = p.groupby("ticker")["High"].transform(lambda s: s.rolling(20).max())
    p["lo20"] = p.groupby("ticker")["Low"].transform(lambda s: s.rolling(20).min())
    panel = p.merge(agg, on=["ticker","day"], how="left")
    panel[["sentiment","mentions","engagement"]] = panel[["sentiment","mentions","engagement"]].fillna(0)
    panel.to_csv(os.path.join(DATA, "panel.csv"), index=False)
    return panel

def pivots(g, n=3):
    h, l = g["High"].values, g["Low"].values
    ph, pl = [], []
    for i in range(n, len(g)-n):
        if h[i] == max(h[i-n:i+n+1]): ph.append(h[i])
        if l[i] == min(l[i-n:i+n+1]): pl.append(l[i])
    return ph, pl

def snapshot(panel):
    rows = []
    for t, g in panel.groupby("ticker"):
        g = g.dropna(subset=["Close"]).sort_values("day")
        last = g.iloc[-1]
        ph, pl = pivots(g.tail(60))
        c = last["Close"]
        res = min([x for x in ph if x > c], default=last["hi20"])
        sup = max([x for x in pl if x < c], default=last["lo20"])
        sent7 = g.tail(7)["sentiment"].mean(); men10 = g.tail(10)["mentions"].sum()
        above = c > last["ma20"] if pd.notna(last["ma20"]) else False
        if above and sent7 > 0.05: direction, pos = "Up", "Long bias"
        elif not above and sent7 < -0.05: direction, pos = "Down", "Short/avoid"
        else: direction, pos = "Flat", "Wait/neutral"
        rows.append(dict(ticker=t, price=round(c,2), sent7=round(sent7,3), mentions10=int(men10),
                         support=round(sup,2), resistance=round(res,2),
                         direction=direction, position=pos, above_ma20=bool(above)))
    return pd.DataFrame(rows)

def model_report(panel):
    """Honest backtest: price-only walk-forward over 2y; price+sentiment on the
    10-day panel with leave-one-day-out. Compare vs naive 'up' baseline."""
    from sklearn.linear_model import LogisticRegression
    out = {}
    for t, g in panel.groupby("ticker"):
        g = g.dropna(subset=["ret","ret_lag1"]).sort_values("day")
        if len(g) < 60: continue
        y = (g["ret"] > 0).astype(int).values
        # price-only walk-forward
        Xp = g[["ret_lag1"]].values; acc_p, acc_n = [], []
        for i in range(120, len(g)-1):
            m = LogisticRegression(max_iter=500).fit(Xp[:i], y[:i])
            acc_p.append(m.predict(Xp[i:i+1])[0] == y[i])
            acc_n.append(y[:i].mean() >= 0.5 and bool(y[i]) or (y[:i].mean() < 0.5 and not y[i]))
        # price+sentiment, leave-one-day-out over recent 60 days
        recent = g.tail(60)
        Xs = recent[["ret_lag1","sentiment","mentions"]].values; ys = (recent["ret"]>0).astype(int).values
        acc_s = []
        for i in range(len(recent)):
            tr = np.arange(len(recent)) != i
            if ys[tr].min() == ys[tr].max(): continue
            m = LogisticRegression(max_iter=500).fit(Xs[tr], ys[tr])
            acc_s.append(m.predict(Xs[i:i+1])[0] == ys[i])
        naive_recent = ys.mean() if ys.mean() >= 0.5 else 1-ys.mean()
        out[t] = dict(price_only_acc=round(np.mean(acc_p),3), naive_acc=round(np.mean(acc_n),3),
                      price_sent_acc=round(np.mean(acc_s),3) if acc_s else None,
                      naive_recent=round(float(naive_recent),3), n_walk=len(acc_p), n_sent=len(acc_s))
    return out

def predict_next(panel):
    """Predict direction of next trading day per ticker from latest features."""
    from sklearn.linear_model import LogisticRegression
    rows = []
    for t, g in panel.groupby("ticker"):
        g = g.dropna(subset=["ret","ret_lag1"]).sort_values("day")
        if len(g) < 40: continue
        y = (g["ret"] > 0).astype(int).values
        X = g[["ret_l1","sent","men"]] = g[["ret_lag1","sentiment","mentions"]]
        m = LogisticRegression(max_iter=500).fit(X.values[:-1], y[:-1])
        prob = m.predict_proba(X.values[-1:])[0]
        pred_dir = "Up" if prob[1] >= 0.5 else "Down"
        last_close = g.iloc[-1]["Close"]; med_move = g["ret"].abs().tail(60).median()
        pred_close = last_close * (1 + med_move if pred_dir=="Up" else 1 - med_move)
        rows.append(dict(ticker=t, as_of=str(g.iloc[-1]["day"].date()), last_close=round(last_close,2),
                         pred_direction=pred_dir, prob_up=round(float(prob[1]),3),
                         pred_close_next=round(pred_close,2)))
    return pd.DataFrame(rows)

if __name__ == "__main__":
    panel = build_panel()
    snap = snapshot(panel); snap.to_csv(os.path.join(DATA,"snapshot.csv"), index=False)
    import json
    mr = model_report(panel)
    json.dump(mr, open(os.path.join(DATA,"model_report.json"),"w"), indent=2)
    pred = predict_next(panel); pred.to_csv(os.path.join(DATA,"predictions.csv"), index=False)
    print(snap.to_string()); print(json.dumps(mr, indent=2)); print(pred.to_string())
