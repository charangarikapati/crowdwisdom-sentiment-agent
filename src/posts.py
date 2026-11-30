"""Load raw Apify/Exa JSON into a unified posts table and score sentiment."""
import json, glob, os, re
from datetime import datetime, timezone
import pandas as pd

RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")

ZH_POS = ["升","漲","涨","看好","買入","买入","破頂","破顶","利好","盈利","增長","增长","紅盤","高收","反彈","反弹","牛市","加倉","強勢","大升","抽升","順勢"]
ZH_NEG = ["跌","挫","看淡","賣出","卖出","利淡","熊市","暴跌","下調","下调","虧損","亏损","減倉","弱势","弱勢","插水","低收","受累","急挫","蒸發"]
KO_POS = ["상승","상향","매수","강세","반등","호재","급등","순매수","신고가","수익","돌파","호실적"]
KO_NEG = ["하락","하향","매도","약세","급락","악재","순매도","손실","저점","폭락","급락","부진"]

def detect_lang(t):
    if re.search(r"[가-힯]", t): return "ko"
    if re.search(r"[一-鿿]", t): return "zh"
    return "en"

def lex_score(t, lang):
    if lang == "en":
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        return SentimentIntensityAnalyzer().polarity_scores(t)["compound"]
    pos = ZH_POS if lang == "zh" else KO_POS
    neg = ZH_NEG if lang == "zh" else KO_NEG
    p = sum(t.count(w) for w in pos); n = sum(t.count(w) for w in neg)
    return (p - n) / (p + n + 1.0)

def _ts(item):
    for k in ("created_at","date","publishedDate","createdAt","postedAt","postDate","timestamp"):
        v = item.get(k)
        if v:
            try: return pd.to_datetime(v, utc=True)
            except Exception: pass
    return None

def _eng(item):
    e = 0
    for k, v in item.items():
        kl = k.lower()
        if isinstance(v, (int, float)) and any(s in kl for s in ("like","reply","replies","comment","view","forward","reaction","share")) and "dislike" not in kl:
            e += v
    return e

def load_all():
    rows = []
    for path in glob.glob(os.path.join(RAW, "*.json")):
        base = os.path.basename(path)[:-5]
        source, ticker = base.rsplit("_", 1)
        items = json.load(open(path))
        for it in items:
            if source == "lihkg":
                text = (it.get("title") or "")
            elif source == "blind":
                text = ((it.get("title") or "") + " " + (it.get("description") or ""))[:2000]
            elif source == "exa":
                text = ((it.get("title") or "") + " " + (it.get("text") or ""))[:2000]
            else:
                text = (it.get("text") or "")[:2000]
            ts = _ts(it)
            if not text.strip() or ts is None: continue
            lang = detect_lang(text)
            rows.append(dict(ticker=ticker, source=source, ts=ts, text=text,
                             engagement=_eng(it), lang=lang, score=lex_score(text, lang),
                             url=it.get("thread_url") or it.get("url") or it.get("id") or ""))
    df = pd.DataFrame(rows)
    import numpy as np
    df["weight"] = 1 + np.log1p(df["engagement"].clip(lower=0))
    return df

EXCH = {".HK": ("Asia/Hong_Kong", 16, 0), ".KS": ("Asia/Seoul", 15, 30)}

def trading_day(ticker, ts):
    suffix = ".HK" if ticker.endswith(".HK") else ".KS"
    tzname, ch, cm = EXCH[suffix]
    local = ts.tz_convert(tzname)
    close = local.replace(hour=ch, minute=cm, second=0, microsecond=0)
    d = local.normalize()
    if local > close: d += pd.Timedelta(days=1)
    while d.weekday() >= 5: d += pd.Timedelta(days=1)
    return d.tz_localize(None)

if __name__ == "__main__":
    df = load_all()
    df["day"] = [trading_day(r.ticker, r.ts) for r in df.itertuples()]
    df.to_csv(os.path.join(RAW, "..", "posts.csv"), index=False)
    print(df.groupby(["ticker","source"]).size().unstack(fill_value=0))
    print("rows:", len(df), "| langs:", df.lang.value_counts().to_dict())
