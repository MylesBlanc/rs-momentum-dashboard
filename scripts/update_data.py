#!/usr/bin/env python3
"""
Fetch price/volume data from Yahoo Finance for the Core Futures universe,
compute 10-day Relative Strength, 5-day trend and volume ratio,
then write a clean JSON file the dashboard can load.
"""

import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

# Universe (ticker, name, sector, index) — target ~50 SPX + ~30 HSI + ~30 STI
UNIVERSE = [
    # ========== S&P 500 (top liquid ~50) ==========
    ("AAPL", "Apple", "Tech", "^GSPC"),
    ("MSFT", "Microsoft", "Tech", "^GSPC"),
    ("NVDA", "NVIDIA", "Tech", "^GSPC"),
    ("AMZN", "Amazon", "Consumer", "^GSPC"),
    ("GOOGL", "Alphabet", "Comm", "^GSPC"),
    ("META", "Meta Platforms", "Comm", "^GSPC"),
    ("AVGO", "Broadcom", "Tech", "^GSPC"),
    ("TSLA", "Tesla", "Auto", "^GSPC"),
    ("BRK-B", "Berkshire Hathaway", "Financials", "^GSPC"),
    ("JPM", "JPMorgan", "Financials", "^GSPC"),
    ("LLY", "Eli Lilly", "Health", "^GSPC"),
    ("V", "Visa", "Financials", "^GSPC"),
    ("UNH", "UnitedHealth", "Health", "^GSPC"),
    ("XOM", "Exxon Mobil", "Energy", "^GSPC"),
    ("MA", "Mastercard", "Financials", "^GSPC"),
    ("COST", "Costco", "Consumer", "^GSPC"),
    ("PG", "Procter & Gamble", "Consumer", "^GSPC"),
    ("JNJ", "Johnson & Johnson", "Health", "^GSPC"),
    ("HD", "Home Depot", "Consumer", "^GSPC"),
    ("ABBV", "AbbVie", "Health", "^GSPC"),
    ("MRK", "Merck", "Health", "^GSPC"),
    ("CVX", "Chevron", "Energy", "^GSPC"),
    ("WMT", "Walmart", "Consumer", "^GSPC"),
    ("BAC", "Bank of America", "Financials", "^GSPC"),
    ("CRM", "Salesforce", "Tech", "^GSPC"),
    ("AMD", "AMD", "Tech", "^GSPC"),
    ("NFLX", "Netflix", "Comm", "^GSPC"),
    ("KO", "Coca-Cola", "Consumer", "^GSPC"),
    ("PEP", "PepsiCo", "Consumer", "^GSPC"),
    ("ADBE", "Adobe", "Tech", "^GSPC"),
    ("ORCL", "Oracle", "Tech", "^GSPC"),
    ("CSCO", "Cisco", "Tech", "^GSPC"),
    ("ACN", "Accenture", "Tech", "^GSPC"),
    ("IBM", "IBM", "Tech", "^GSPC"),
    ("INTC", "Intel", "Tech", "^GSPC"),
    ("QCOM", "Qualcomm", "Tech", "^GSPC"),
    ("TXN", "Texas Instruments", "Tech", "^GSPC"),
    ("AMAT", "Applied Materials", "Tech", "^GSPC"),
    ("NOW", "ServiceNow", "Tech", "^GSPC"),
    ("ISRG", "Intuitive Surgical", "Health", "^GSPC"),
    ("TMO", "Thermo Fisher", "Health", "^GSPC"),
    ("DHR", "Danaher", "Health", "^GSPC"),
    ("ABT", "Abbott", "Health", "^GSPC"),
    ("PFE", "Pfizer", "Health", "^GSPC"),
    ("PM", "Philip Morris", "Consumer", "^GSPC"),
    ("MCD", "McDonald's", "Consumer", "^GSPC"),
    ("NKE", "Nike", "Consumer", "^GSPC"),
    ("DIS", "Disney", "Comm", "^GSPC"),
    ("CMCSA", "Comcast", "Comm", "^GSPC"),
    ("T", "AT&T", "Comm", "^GSPC"),
    ("VZ", "Verizon", "Comm", "^GSPC"),
    ("GE", "GE Aerospace", "Industrials", "^GSPC"),
    ("CAT", "Caterpillar", "Industrials", "^GSPC"),
    ("RTX", "RTX", "Industrials", "^GSPC"),
    ("HON", "Honeywell", "Industrials", "^GSPC"),
    ("UNP", "Union Pacific", "Industrials", "^GSPC"),
    ("BA", "Boeing", "Industrials", "^GSPC"),
    ("GS", "Goldman Sachs", "Financials", "^GSPC"),
    ("MS", "Morgan Stanley", "Financials", "^GSPC"),
    ("BLK", "BlackRock", "Financials", "^GSPC"),
    ("SPGI", "S&P Global", "Financials", "^GSPC"),
    ("AXP", "American Express", "Financials", "^GSPC"),
    ("SCHW", "Charles Schwab", "Financials", "^GSPC"),
    ("C", "Citigroup", "Financials", "^GSPC"),
    ("WFC", "Wells Fargo", "Financials", "^GSPC"),
    ("LIN", "Linde", "Materials", "^GSPC"),
    ("NEE", "NextEra Energy", "Utilities", "^GSPC"),
    ("SO", "Southern Co", "Utilities", "^GSPC"),
    ("PLD", "Prologis", "REIT", "^GSPC"),
    ("AMT", "American Tower", "REIT", "^GSPC"),

    # ========== Hang Seng (HSI) ~30 ==========
    ("0700.HK", "Tencent", "Comm", "^HSI"),
    ("9988.HK", "Alibaba", "Consumer", "^HSI"),
    ("3690.HK", "Meituan", "Consumer", "^HSI"),
    ("1810.HK", "Xiaomi", "Tech", "^HSI"),
    ("0939.HK", "CCB", "Financials", "^HSI"),
    ("1299.HK", "AIA", "Financials", "^HSI"),
    ("2318.HK", "Ping An", "Financials", "^HSI"),
    ("0388.HK", "HKEX", "Financials", "^HSI"),
    ("1398.HK", "ICBC", "Financials", "^HSI"),
    ("3988.HK", "Bank of China", "Financials", "^HSI"),
    ("0005.HK", "HSBC", "Financials", "^HSI"),
    ("1211.HK", "BYD", "Auto", "^HSI"),
    ("9618.HK", "JD.com", "Consumer", "^HSI"),
    ("9888.HK", "Baidu", "Tech", "^HSI"),
    ("0992.HK", "Lenovo", "Tech", "^HSI"),
    ("2382.HK", "Sunny Optical", "Tech", "^HSI"),
    ("2020.HK", "ANTA Sports", "Consumer", "^HSI"),
    ("2269.HK", "Wuxi Biologics", "Health", "^HSI"),
    ("1093.HK", "CSPC Pharma", "Health", "^HSI"),
    ("0883.HK", "CNOOC", "Energy", "^HSI"),
    ("0027.HK", "Galaxy Entertainment", "Consumer", "^HSI"),
    ("0175.HK", "Geely Auto", "Auto", "^HSI"),
    ("0669.HK", "Techtronic", "Industrials", "^HSI"),
    ("2388.HK", "BOC Hong Kong", "Financials", "^HSI"),
    ("0011.HK", "Hang Seng Bank", "Financials", "^HSI"),
    ("0001.HK", "CK Hutchison", "Conglomerate", "^HSI"),
    ("0002.HK", "CLP Holdings", "Utilities", "^HSI"),
    ("0003.HK", "HK & China Gas", "Utilities", "^HSI"),
    ("0016.HK", "SHK Properties", "REIT", "^HSI"),
    ("1109.HK", "China Resources Land", "REIT", "^HSI"),
    ("0688.HK", "China Overseas", "REIT", "^HSI"),
    ("1928.HK", "Sands China", "Consumer", "^HSI"),
    ("2313.HK", "Shenzhou Intl", "Consumer", "^HSI"),
    ("6862.HK", "Haidilao", "Consumer", "^HSI"),

    # ========== STI (Singapore) ~30 ==========
    ("D05.SI", "DBS", "Financials", "^STI"),
    ("O39.SI", "OCBC", "Financials", "^STI"),
    ("U11.SI", "UOB", "Financials", "^STI"),
    ("Z74.SI", "Singtel", "Comm", "^STI"),
    ("C6L.SI", "Singapore Airlines", "Consumer", "^STI"),
    ("BN4.SI", "Keppel", "Conglomerate", "^STI"),
    ("F34.SI", "Wilmar", "Consumer", "^STI"),
    ("S68.SI", "Singapore Exchange", "Financials", "^STI"),
    ("C38U.SI", "CapitaLand Integrated", "REIT", "^STI"),
    ("A17U.SI", "CapitaLand Ascendas REIT", "REIT", "^STI"),
    ("J36.SI", "Jardine Matheson", "Conglomerate", "^STI"),
    ("U14.SI", "UOL", "REIT", "^STI"),
    ("H78.SI", "Hongkong Land", "REIT", "^STI"),
    ("Y92.SI", "Thai Beverage", "Consumer", "^STI"),
    ("G13.SI", "Genting Singapore", "Consumer", "^STI"),
    ("C09.SI", "City Developments", "REIT", "^STI"),
    ("S63.SI", "ST Engineering", "Industrials", "^STI"),
    ("V03.SI", "Venture Corporation", "Tech", "^STI"),
    ("BS6.SI", "Yangzijiang", "Industrials", "^STI"),
    ("N2IU.SI", "Mapletree Pan Asia", "REIT", "^STI"),
    ("M44U.SI", "Mapletree Logistics", "REIT", "^STI"),
    ("AJBU.SI", "Keppel DC REIT", "REIT", "^STI"),
    ("ME8U.SI", "Mapletree Industrial", "REIT", "^STI"),
    ("C52.SI", "ComfortDelGro", "Consumer", "^STI"),
    ("S58.SI", "SATS", "Consumer", "^STI"),
    ("U96.SI", "Sembcorp Industries", "Utilities", "^STI"),
    ("CC3.SI", "StarHub", "Comm", "^STI"),
    ("J69U.SI", "Frasers Centrepoint", "REIT", "^STI"),
    ("BUOU.SI", "Frasers Logistics", "REIT", "^STI"),
    ("T82U.SI", "Suntec REIT", "REIT", "^STI"),
    ("C31.SI", "CapitaLand Investment", "Financials", "^STI"),
    ("9CI.SI", "CapitaLand Ascott Trust", "REIT", "^STI"),
]

INDICES = ["^GSPC", "^HSI", "^STI", "DX-Y.NYB", "^TNX"]


def fetch_chart(symbol: str):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=2mo"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode())
    result = data.get("chart", {}).get("result", [None])[0]
    if not result:
        return None
    timestamps = result.get("timestamp") or []
    quote = (result.get("indicators") or {}).get("quote", [{}])[0]
    closes = quote.get("close") or []
    volumes = quote.get("volume") or []
    series = []
    for i, ts in enumerate(timestamps):
        c = closes[i] if i < len(closes) else None
        if c is not None:
            series.append({"close": float(c), "volume": float(volumes[i] or 0)})
    return series


def calc_return(series, days):
    if not series or len(series) < days + 1:
        return None
    end = series[-1]["close"]
    start = series[-1 - days]["close"]
    return (end / start - 1) * 100


def calc_trend(series, days=5):
    if not series or len(series) < days + 1:
        return "—"
    chg = series[-1]["close"] / series[-1 - days]["close"] - 1
    if chg > 0.005:
        return "Up"
    if chg < -0.005:
        return "Down"
    return "Flat"


def calc_vol_ratio(series, lookback=20):
    if not series or len(series) < lookback + 1:
        return None
    recent = series[-1]["volume"]
    avg = sum(s["volume"] for s in series[-1 - lookback : -1]) / lookback
    return recent / avg if avg > 0 else None


def main():
    print(f"Universe size: {len(UNIVERSE)}")
    print("Fetching indices...")
    index_data = {}
    for sym in INDICES:
        try:
            index_data[sym] = fetch_chart(sym)
            print(f"  {sym}: OK")
        except Exception as e:
            print(f"  {sym}: FAIL ({e})")
            index_data[sym] = None
        time.sleep(0.35)

    rows = []
    print("\nFetching stocks...")
    for ticker, name, sector, idx in UNIVERSE:
        try:
            series = fetch_chart(ticker)
            idx_series = index_data.get(idx)
            if not series or len(series) < 15 or not idx_series or len(idx_series) < 15:
                print(f"  {ticker}: insufficient data")
                continue

            stock_ret = calc_return(series, 10)
            index_ret = calc_return(idx_series, 10)
            if stock_ret is None or index_ret is None:
                continue

            rs = stock_ret - index_ret
            trend = calc_trend(series, 5)
            vol = calc_vol_ratio(series, 20)
            last_close = series[-1]["close"]
            pass_filter = (trend in ("Up", "Flat")) and (vol is None or vol > 1.0)

            rows.append({
                "ticker": ticker,
                "name": name,
                "sector": sector,
                "last_close": round(last_close, 2),
                "rs": round(rs, 2),
                "trend": trend,
                "vol": round(vol, 2) if vol is not None else None,
                "pass": pass_filter,
            })
            print(f"  {ticker}: {last_close:.2f}  RS {rs:+.1f}%")
        except Exception as e:
            print(f"  {ticker}: FAIL ({e})")
        time.sleep(0.30)

    rows.sort(key=lambda r: r["rs"], reverse=True)

    regime = {"equity": "Neutral", "rates": "Neutral", "usd": "Neutral", "overall": "NEUTRAL"}
    spx = index_data.get("^GSPC")
    if spx:
        r5 = calc_return(spx, 5)
        if r5 is not None:
            if r5 > 1.5:
                regime["equity"] = "Risk-On"
            elif r5 < -1.5:
                regime["equity"] = "Risk-Off"

    tnx = index_data.get("^TNX")
    if tnx and len(tnx) > 5:
        chg = tnx[-1]["close"] - tnx[-6]["close"]
        if chg > 0.15:
            regime["rates"] = "Tightening"
        elif chg < -0.15:
            regime["rates"] = "Easing"

    usd = index_data.get("DX-Y.NYB")
    if usd:
        r5 = calc_return(usd, 5)
        if r5 is not None:
            if r5 > 0.8:
                regime["usd"] = "Strong"
            elif r5 < -0.8:
                regime["usd"] = "Weak"

    if regime["equity"] == "Risk-On" and regime["rates"] != "Tightening" and regime["usd"] != "Strong":
        regime["overall"] = "ALLOW LONGS"
    elif regime["equity"] == "Risk-Off" or regime["rates"] == "Tightening":
        regime["overall"] = "CAUTION / NO NEW"

    payload = {
        "updated": datetime.now(timezone.utc).isoformat(),
        "source": "Yahoo Finance via GitHub Action",
        "count": len(rows),
        "universe_size": len(UNIVERSE),
        "regime": regime,
        "rows": rows,
    }

    out_dir = Path("data")
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / "latest.json"
    out_path.write_text(json.dumps(payload, indent=2))
    print(f"\nWrote {len(rows)} / {len(UNIVERSE)} names → {out_path}")


if __name__ == "__main__":
    main()
