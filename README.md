# CWT Hang Seng / KRX Exchange Sentiment Agent

Intern take-home task by Charan Garikapati (B.Tech CSE, VIT Vellore, Class of 2028).
GitHub: https://github.com/charangarikapati | Portfolio: https://charangarikapati.github.io/charanportfolio/

## What it does
Collects the last ~10 days of retail-investor chatter and news for 5 assets on
HKEX (Hang Seng) and 5 on KRX (Korea), scores sentiment, aligns it with daily
price bars, and produces a per-exchange visual report plus next-day (n+1)
direction predictions that can be checked against actual closes.

- HK sources: LIHKG (forum threads) + Telegram keyword search
- Korea sources: Telegram keyword search + Blind posts
- News for all 10 tickers: Exa search API
- Prices: Yahoo Finance daily bars (2 years, auto-adjusted)

## Data collection (Apify actors, run on free $5 credit)
| Source | Actor | Actor ID |
|---|---|---|
| LIHKG | claude_code_reviewer/lihkg-scraper-en | PJDFRxJdpPknN9nYn |
| Telegram | lofomachines/telegram-keyword-search-scraper | kCdMrRb7UiSRSFYeO |
| Blind | hypebridge/blind-post-scraper | h4IM5lZDxLlFcQ3yx |

Each item keeps its UTC timestamp, text and engagement counts
(likes/replies/views where the actor provides them).

## Setup and run
```bash
pip install -r requirements.txt
export APIFY_TOKEN=...   # Apify personal API token
export EXA_API_KEY=...   # Exa API key
python src/collect.py    # scrape + cache raw JSON to data/raw/ (resumable)
python src/posts.py      # unify, detect language, score sentiment -> data/posts.csv
python src/prices.py     # 2y daily bars -> data/prices.csv
python src/analyze.py    # panel, levels, signals, model -> data/predictions.csv
python src/report.py     # visual report -> report/hkex_report.html, report/krx_report.html
python src/evaluate.py   # AFTER next close: checks predictions vs actual
```

## Method
- **Trading-day alignment:** posts convert to exchange-local time
  (Asia/Hong_Kong close 16:00, Asia/Seoul close 15:30). Anything after the
  close maps to the next trading day; weekends roll to Monday. Exchange
  holidays are not modelled (limitation).
- **Sentiment:** language detection per post (Chinese / Korean / English).
  Chinese and Korean posts use a hand-built finance lexicon (Cantonese/Chinese
  and Korean market terms, e.g. 利好/利淡, 호재/악재); English posts use VADER.
  Daily sentiment per ticker is the engagement-weighted mean.
- **Levels:** support/resistance from 3-day pivots over the last 60 sessions,
  falling back to the 20-day rolling low/high.
- **Direction / position:** price vs 20-day MA plus 7-day sentiment:
  above MA and positive sentiment -> Up / Long bias; below MA and negative ->
  Down / Short or avoid; otherwise Flat / Wait.
- **Prediction (n+1):** logistic regression on lagged return + sentiment +
  mention count, trained on the available history. Predicted close uses the
  last close +/- the 60-day median absolute move. `evaluate.py` checks the
  calls against the actual next close.

## Honest evaluation
- Price-only walk-forward backtest over 2 years is reported against a naive
  majority-class baseline, per ticker, in `data/model_report.json`.
- The sentiment model is also validated leave-one-day-out, but the social panel
  only covers ~10 days, so those numbers are indicative, not conclusive.
- On several tickers the price-only model does not beat the naive baseline;
  the report shows the numbers as they are.

## Limitations
- Partial data: some source/keyword pairs returned few or no items (e.g. Blind
  has little Korean coverage, Telegram keyword search is channel-dependent).
- Lexicon sentiment misses sarcasm and context; VADER is English-tuned.
- Apify free credit ($5) capped scrape volume; results are cached so reruns
  cost nothing.
- Posts are matched to assets by keyword; a post can mention several tickers
  and is only counted for the one it was scraped for.
- Weekday calendar approximates trading days; exchange holidays are ignored.

## Repo layout
- `src/config.py` - assets, keywords, actor IDs (no secrets; tokens via env)
- `src/collect.py` - Apify + Exa collection with on-disk cache
- `src/posts.py` - unified posts table + sentiment scoring
- `src/prices.py` - price download
- `src/analyze.py` - panel, levels, signals, model, predictions
- `src/report.py` - plotly HTML report per exchange
- `src/evaluate.py` - post-hoc prediction check
