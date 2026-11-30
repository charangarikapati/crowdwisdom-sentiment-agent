"""Per-exchange HTML report: summary table + sentiment bars + per-ticker price charts."""
import os, pandas as pd, plotly.graph_objects as go
import plotly.io as pio
from plotly.subplots import make_subplots
from config import EXCHANGES

DATA = os.path.join(os.path.dirname(__file__), "..", "data")
OUT = os.path.join(os.path.dirname(__file__), "..", "report")
os.makedirs(OUT, exist_ok=True)

panel = pd.read_csv(os.path.join(DATA,"panel.csv"), parse_dates=["day"])
snap = pd.read_csv(os.path.join(DATA,"snapshot.csv"))
pred = pd.read_csv(os.path.join(DATA,"predictions.csv"))
names = {a["ticker"]: a["name"] for e in EXCHANGES.values() for a in e["assets"]}
STAMP = pd.Timestamp.now("UTC").strftime("%Y-%m-%d %H:%M UTC")

def table_fig(s):
    return go.Figure(go.Table(
        header=dict(values=["Ticker","Name","Price","Sentiment 7d","Mentions 10d","Direction","Position","Support","Resistance","Pred n+1","Pred close"]),
        cells=dict(values=[s.ticker,s["name"],s.price,s.sent7,s.mentions10,s.direction,s.position,s.support,s.resistance,s.pred_direction,s.pred_close_next],
                   align="left")))

def sent_fig(s, exch):
    f = make_subplots(rows=1, cols=2, subplot_titles=("7-day avg sentiment (engagement-weighted)","10-day mention count"))
    f.add_trace(go.Bar(x=s["name"], y=s.sent7, marker_color=["green" if v>0 else "red" for v in s.sent7]), row=1,col=1)
    f.add_trace(go.Bar(x=s["name"], y=s.mentions10, marker_color="steelblue"), row=1,col=2)
    f.update_layout(height=380, showlegend=False, title=exch+" social pulse")
    return f

def price_figs(tickers):
    figs = []
    for t in tickers:
        g = panel[panel.ticker==t].dropna(subset=["Close"]).tail(30)
        r = snap[snap.ticker==t].iloc[0]
        f = go.Figure()
        f.add_trace(go.Scatter(x=g.day, y=g.Close, mode="lines", name=names[t]))
        f.add_hline(y=r.support, line_dash="dot", line_color="green", annotation_text=f"support {r.support}")
        f.add_hline(y=r.resistance, line_dash="dot", line_color="red", annotation_text=f"resistance {r.resistance}")
        f.update_layout(height=280, title=f"{names[t]} ({t}) - last 30 sessions", margin=dict(t=40,b=30))
        figs.append(f)
    return figs

for exch, cfg in EXCHANGES.items():
    tickers = [a["ticker"] for a in cfg["assets"]]
    s = snap[snap.ticker.isin(tickers)].copy()
    s["name"] = s.ticker.map(names)
    s = s.merge(pred[["ticker","pred_direction","pred_close_next","prob_up"]], on="ticker", how="left")
    s = s.sort_values(["mentions10","sent7"], ascending=False)
    parts = [f"<h1>{exch} sentiment report</h1><p>Generated {STAMP}. Sorted by 10-day mentions then sentiment. "
             "Sentiment: lexicon (zh/ko) + VADER (en), engagement-weighted. Prices: Yahoo Finance daily.</p>"]
    parts.append(pio.to_html(table_fig(s), full_html=False, include_plotlyjs="cdn"))
    parts.append(pio.to_html(sent_fig(s, exch), full_html=False, include_plotlyjs=False))
    for f in price_figs(tickers):
        parts.append(pio.to_html(f, full_html=False, include_plotlyjs=False))
    html = "<html><head><meta charset='utf-8'><title>"+exch+"</title></head><body>" + "\n".join(parts) + "</body></html>"
    fn = os.path.join(OUT, exch.split()[0].lower()+"_report.html")
    open(fn,"w").write(html)
    print("saved", fn)
    # PNG previews for verification
    table_fig(s).write_image(os.path.join(OUT, exch.split()[0].lower()+"_table.png"), width=1500, height=340)
    sent_fig(s, exch).write_image(os.path.join(OUT, exch.split()[0].lower()+"_pulse.png"), width=1300, height=400)
    price_figs(tickers)[0].write_image(os.path.join(OUT, exch.split()[0].lower()+"_price1.png"), width=1100, height=300)
    print("previews done")
