"""Collect social posts (Apify) and news (Exa) for the last LOOKBACK_DAYS days.
Raw responses are cached in data/raw so the rest of the pipeline can run offline.
Usage: APIFY_TOKEN=... EXA_API_KEY=... python src/collect.py [--max-tg 40] [--max-lihkg 25] [--max-blind 12]
"""
import argparse, json, os, time, datetime as dt
from urllib.parse import quote
import requests
from config import *

RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(RAW, exist_ok=True)


def run_actor(actor_id, payload, timeout=170):
    r = requests.post(f"https://api.apify.com/v2/acts/{actor_id}/run-sync-get-dataset-items",
                      params={"token": APIFY_TOKEN, "timeout": 160}, json=payload, timeout=timeout)
    r.raise_for_status()
    return r.json()


def save(name, obj):
    with open(os.path.join(RAW, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-tg", type=int, default=40)
    ap.add_argument("--max-lihkg", type=int, default=25)
    ap.add_argument("--max-blind", type=int, default=12)
    a = ap.parse_args()
    after = (dt.date.today() - dt.timedelta(days=LOOKBACK_DAYS)).isoformat()
    manifest = {"collected_at": dt.datetime.utcnow().isoformat() + "Z", "after": after, "actors": ACTORS, "runs": []}
    for ex, cfg in EXCHANGES.items():
        for asset in cfg["assets"]:
            t = asset["ticker"]
            jobs = []
            if "lihkg" in cfg["sources"]:
                jobs.append(("lihkg", {"mode": "search", "keywords": asset["lihkg"], "maxItems": a.max_lihkg, "order": "desc_create_time"}))
            if "telegram" in cfg["sources"]:
                cc, lang = ("hk", "zh") if ex.startswith("HKEX") else ("kr", "ko")
                jobs.append(("telegram", {"mode": "keyword", "keywords": asset["tg"], "maxResultsPerKeyword": a.max_tg,
                                          "afterDate": after, "countryCode": cc, "languageCode": lang}))
            if "blind" in cfg["sources"]:
                jobs.append(("blind", {"startUrls": [{"url": "https://www.teamblind.com/search/" + quote(asset["blind"])}],
                                       "maxItems": a.max_blind, "maxPages": 2}))
            for src, payload in jobs:
                fn = f"{src}_{t}.json"
                if os.path.exists(os.path.join(RAW, fn)):
                    continue
                try:
                    items = run_actor(ACTORS[src]["id"], payload)
                except Exception as e:  # keep going, record the failure
                    print("FAILED", src, t, e); items = []
                save(fn, items)
                manifest["runs"].append({"source": src, "ticker": t, "input": payload, "items": len(items)})
                print(src, t, len(items))
            # news via Exa
            fn = f"exa_{t}.json"
            if EXA_API_KEY and not os.path.exists(os.path.join(RAW, fn)):
                r = requests.post("https://api.exa.ai/search", headers={"x-api-key": EXA_API_KEY},
                                  json={"query": asset["exa"], "numResults": 10, "type": "auto", "category": "news",
                                        "startPublishedDate": after + "T00:00:00.000Z",
                                        "contents": {"text": {"maxCharacters": 1200}}}, timeout=60)
                res = r.json().get("results", [])
                save(fn, res)
                manifest["runs"].append({"source": "exa", "ticker": t, "items": len(res)})
                print("exa", t, len(res))
    mp = os.path.join(RAW, "..", "run_manifest.json")
    old = json.load(open(mp)) if os.path.exists(mp) else {"runs": []}
    manifest["runs"] = old.get("runs", []) + manifest["runs"]
    json.dump(manifest, open(mp, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
