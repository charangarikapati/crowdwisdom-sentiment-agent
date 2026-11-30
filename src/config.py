"""Assets, search keywords and actor IDs. No secrets here: tokens come from env vars."""
import os

APIFY_TOKEN = os.environ.get("APIFY_TOKEN", "")
EXA_API_KEY = os.environ.get("EXA_API_KEY", "")

LOOKBACK_DAYS = 10

# Apify actors used (reproducible by actor ID)
ACTORS = {
    "lihkg": {"name": "claude_code_reviewer/lihkg-scraper-en", "id": "PJDFRxJdpPknN9nYn"},
    "telegram": {"name": "lofomachines/telegram-keyword-search-scraper", "id": "kCdMrRb7UiSRSFYeO"},
    "blind": {"name": "hypebridge/blind-post-scraper", "id": "h4IM5lZDxLlFcQ3yx"},
}

EXCHANGES = {
    "HKEX (Hang Seng)": {
        "tz": "Asia/Hong_Kong",
        "sources": ["lihkg", "telegram"],
        "assets": [
            {"ticker": "0700.HK", "name": "Tencent Holdings", "tg": ["騰訊 股價", "Tencent 0700"], "lihkg": ["騰訊"], "exa": "Tencent Holdings 0700.HK stock"},
            {"ticker": "9988.HK", "name": "Alibaba Group", "tg": ["阿里巴巴 股價", "Alibaba 9988"], "lihkg": ["阿里"], "exa": "Alibaba Group 9988.HK stock"},
            {"ticker": "0005.HK", "name": "HSBC Holdings", "tg": ["滙豐 股價", "HSBC 0005"], "lihkg": ["滙豐"], "exa": "HSBC Holdings 0005.HK stock"},
            {"ticker": "1299.HK", "name": "AIA Group", "tg": ["友邦 股價", "AIA 1299"], "lihkg": ["友邦"], "exa": "AIA Group 1299.HK stock"},
            {"ticker": "3690.HK", "name": "Meituan", "tg": ["美團 股價", "Meituan 3690"], "lihkg": ["美團"], "exa": "Meituan 3690.HK stock"},
        ],
    },
    "KRX (Korea)": {
        "tz": "Asia/Seoul",
        "sources": ["telegram", "blind"],
        "assets": [
            {"ticker": "005930.KS", "name": "Samsung Electronics", "tg": ["삼성전자 주가", "Samsung Electronics 005930"], "blind": "Samsung Electronics", "exa": "Samsung Electronics 005930 stock"},
            {"ticker": "000660.KS", "name": "SK Hynix", "tg": ["SK하이닉스 주가", "SK Hynix 000660"], "blind": "SK Hynix", "exa": "SK Hynix 000660 stock"},
            {"ticker": "005380.KS", "name": "Hyundai Motor", "tg": ["현대차 주가", "Hyundai Motor 005380"], "blind": "Hyundai Motor", "exa": "Hyundai Motor 005380 stock"},
            {"ticker": "035420.KS", "name": "NAVER", "tg": ["네이버 주가", "NAVER 035420"], "blind": "Naver", "exa": "NAVER Corp 035420 stock"},
            {"ticker": "068270.KS", "name": "Celltrion", "tg": ["셀트리온 주가", "Celltrion 068270"], "blind": "Celltrion", "exa": "Celltrion 068270 stock"},
        ],
    },
}
ASSETS = [a["ticker"] for _e in EXCHANGES.values() for a in _e["assets"]]
