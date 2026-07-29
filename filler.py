#!/usr/bin/env python3
"""
Filler script - web-scraping edition (no AI calls).

Fills "Product Name" / "Market/Exchange" / "Industry" cells for Stocks, Forex,
(CME-family) Futures, Options On Futures, Options (Future Style), and
Equity/Index Options rows in a work_list_chunk_XX.csv:

  - Stocks (etnet.com.hk for HK-listed codes, yfinance for everything else)
      - numeric code / .HK suffix / currency == HKD -> etnet.com.hk company
        info page, with a yfinance fallback if etnet has nothing for it
      - everything else (US, Tokyo, etc.) -> yfinance
  - Forex - no scraping needed, it's derived data:
      - Market/Exchange and Industry are structurally NOT APPLICABLE for a
        spot FX pair (no exchange, no single-industry underlying)
      - Product Name is built from a bundled ISO 4217 currency-code table as
        "<Base>/<Quote> Spot Forex Pair" (the same house format and citation
        - the ISO 4217 standard - your AI process already uses)
  - Futures - only CME-family (Globex) contracts are covered:
      - the code's product-line root is parsed off deterministically (Globex
        codes are always ROOT + one month letter + a 1-2 digit year, so this
        needs no lookup table, just string slicing from the right)
      - that root is looked up as a Yahoo Finance continuous-future ticker
        (e.g. MGCZ5 -> root MGC -> MGC=F -> "Micro Gold Futures")
      - Industry is structurally NOT APPLICABLE (no single-industry underlying)
      - HKEX-listed index futures (MHI, HHI, HSI, ...) are NOT covered - Yahoo
        Finance doesn't carry them and HKEX has no code-driven lookup page
        (each product has a hand-built URL, not a `?code=` parameter like
        etnet) - these are left for the AI pass
  - Options On Futures / Options (Future Style) - handled identically to
    Futures, reusing the exact same root lookup and cache:
      - the "symbol" column here is usually just the bare product-line root
        with no expiry (e.g. "MES", "MHI" - not "MESZ5"), unlike Futures
        rows which always carry one; the root resolver tries stripping a
        month/year suffix first and falls back to using the whole symbol
        as the root if there isn't one, so either shape works
      - Market/Exchange is filled straight from the underlying future's
        exchange - an option on a future always trades on that same
        exchange (unlike an equity option, it is never multi-listed)
      - Industry is NOT APPLICABLE, same reasoning as Futures
      - the same CME-scraping-is-blocked and HKEX-not-on-Yahoo limitations
        apply, so e.g. MES specifically is currently left for AI (Yahoo's
        name field truncates it) and MHI always will be (HKEX isn't on
        Yahoo Finance)
  - Equity and Index Options - the "symbol" column is just the underlying
    ticker here (e.g. XEC), no strike/expiry:
      - Index roots (SPX, VIX, NDX, HSI, ...) are a bundled, fixed list:
          - Industry -> NOT APPLICABLE (no single-industry underlying)
          - Market/Exchange -> the exchange that exclusively lists that
            specific index product (e.g. SPX/VIX/NDX/RUT/DJX are all
            Cboe-proprietary; HSI/HHI/HSCEI/MHI/MCH are HKEX's) - this is a
            fixed fact about the product, not a per-trade lookup
          - Product Name -> NOT attempted (no bundled index-name table)
      - Everything else is a single-stock option, researched via the same
        underlying-company lookup as Stocks:
          - Industry / Product Name -> the underlying company's sector /
            name (same MEDIUM-confidence portal data as a Stocks row)
          - Market/Exchange -> the OPTION's own listing venue, not the
            underlying's - only filled where that's unambiguous (HK options
            trade on HKEX itself; Japan's listed options are consolidated on
            Osaka Exchange). US single-stock options are multi-listed across
            many OPRA exchanges with no single answer, so those are left for
            the AI pass rather than guessed at.

This deliberately does NOT try to cover every asset category or every
column. Options-on-Futures rows, unrecognized column names, and symbols no
source can resolve (including anything delisted/renamed since the trade -
Yahoo Finance and etnet only carry currently-listed tickers) are left OUT of
the output patch entirely.

Once a run finishes, the input work_list_chunk_XX.csv is REWRITTEN IN PLACE
to contain only the rows that were NOT filled (every row covered by the
patch JSON is removed from it). Nothing is lost - every filled row's data
still lives in patch_work_list_chunk_XX.json - but the CSV itself becomes
the leftover list, ready to be fed into your separate AI-based fill process
without any extra file to track. Partial coverage is the point - this
script is meant to knock out the cheap, mechanical majority of rows before
AI touches anything.

Install:
    pip install requests beautifulsoup4 yfinance

Usage:
    python filler_scrape.py work_list_chunk_03.csv
    python filler_scrape.py work_list_chunk_03.csv --out patch_work_list_chunk_03.json

    # or with no argument at all (e.g. VS Code's Run button): auto-discovers
    # every work_list_chunk_*.csv next to this script and processes whichever
    # ones don't already have a patch_work_list_chunk_*.json next to them.
    python filler_scrape.py
    python filler_scrape.py --force   # reprocess even ones already done
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

try:
    from bs4 import BeautifulSoup
except ImportError:
    print("ERROR: beautifulsoup4 is required. Install with: pip install beautifulsoup4", file=sys.stderr)
    raise

try:
    import yfinance as yf
except ImportError:
    yf = None  # yfinance-backed lookups will just be skipped

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------

REQUIRED_COLUMNS = [
    "row_id",
    "target_file",
    "asset_category",
    "column",
    "symbol",
    "currency",
    "trade_date",
]

PRODUCT_NAME_COLUMNS = {"Name of Product", "Product Name", "Name"}
MARKET_COLUMNS = {"Market/Exchange", "Market / Exchange", "Exchange"}
INDUSTRY_COLUMNS = {"Industry", "Sector"}
TARGET_COLUMNS = PRODUCT_NAME_COLUMNS | MARKET_COLUMNS | INDUSTRY_COLUMNS

HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    )
}
HTTP_TIMEOUT = 15
PORTAL_CONFIDENCE = "MEDIUM"  # etnet and Yahoo Finance are finance portals,
                               # not official exchange/issuer sources - never HIGH here

# yfinance's fullExchangeName / exchange codes -> the "Full Name (ABBR)"
# convention used by the rest of the pipeline. Unmapped exchanges are left
# blank rather than guessed at.
EXCHANGE_MAP = {
    "nasdaqgs": "NASDAQ",
    "nasdaqgm": "NASDAQ",
    "nasdaqcm": "NASDAQ",
    "nasdaq": "NASDAQ",
    "nms": "NASDAQ",
    "nyq": "New York Stock Exchange (NYSE)",
    "nyse": "New York Stock Exchange (NYSE)",
    "new york stock exchange": "New York Stock Exchange (NYSE)",
    "ase": "NYSE American",
    "nyseamerican": "NYSE American",
    "nyse american": "NYSE American",
    "pcx": "NYSE Arca",
    "nyse arca": "NYSE Arca",
    "hkg": "Hong Kong Stock Exchange (HKEX)",
    "hkse": "Hong Kong Stock Exchange (HKEX)",
    "jpx": "Tokyo Stock Exchange (TSE)",
    "tokyo": "Tokyo Stock Exchange (TSE)",
    "lse": "London Stock Exchange (LSE)",
    "london": "London Stock Exchange (LSE)",
    "tor": "Toronto Stock Exchange (TSX)",
    "toronto": "Toronto Stock Exchange (TSX)",
    "asx": "Australian Securities Exchange (ASX)",
    "ses": "Singapore Exchange (SGX)",
    "sgx": "Singapore Exchange (SGX)",
    "shanghai": "Shanghai Stock Exchange (SSE)",
    "shh": "Shanghai Stock Exchange (SSE)",
    "shenzhen": "Shenzhen Stock Exchange (SZSE)",
    "shz": "Shenzhen Stock Exchange (SZSE)",
    # CME-family futures exchanges (all part of CME Group, but each is its
    # own designated contract market)
    "cme": "Chicago Mercantile Exchange (CME)",
    "cbt": "Chicago Board of Trade (CBOT)",
    "cbot": "Chicago Board of Trade (CBOT)",
    "cmx": "Commodity Exchange (COMEX)",
    "comex": "Commodity Exchange (COMEX)",
    "nym": "New York Mercantile Exchange (NYMEX)",
    "ny mercantile": "New York Mercantile Exchange (NYMEX)",
    "nymex": "New York Mercantile Exchange (NYMEX)",
}

# ISO 4217 currency codes -> full English name, used to build forex Product
# Names ("<Base>/<Quote> Spot Forex Pair") without needing any live lookup -
# this is fixed, standardized reference data, not something to scrape.
FX_CURRENCY_NAMES = {
    "USD": "United States Dollar",
    "HKD": "Hong Kong Dollar",
    "JPY": "Japanese Yen",
    "EUR": "Euro",
    "GBP": "British Pound",
    "CNY": "Chinese Yuan",
    "CNH": "Chinese Yuan (Offshore)",
    "AUD": "Australian Dollar",
    "NZD": "New Zealand Dollar",
    "CAD": "Canadian Dollar",
    "CHF": "Swiss Franc",
    "SGD": "Singapore Dollar",
    "KRW": "South Korean Won",
    "THB": "Thai Baht",
    "MYR": "Malaysian Ringgit",
    "INR": "Indian Rupee",
    "IDR": "Indonesian Rupiah",
    "PHP": "Philippine Peso",
    "VND": "Vietnamese Dong",
    "TWD": "New Taiwan Dollar",
    "MOP": "Macanese Pataca",
    "ZAR": "South African Rand",
    "SEK": "Swedish Krona",
    "NOK": "Norwegian Krone",
    "DKK": "Danish Krone",
    "MXN": "Mexican Peso",
    "TRY": "Turkish Lira",
    "RUB": "Russian Ruble",
    "BRL": "Brazilian Real",
    "PLN": "Polish Zloty",
    "AED": "UAE Dirham",
    "SAR": "Saudi Riyal",
    "ILS": "Israeli New Shekel",
}
FX_SOURCE_URL = "https://en.wikipedia.org/wiki/ISO_4217"
FX_CONFIDENCE = "HIGH"  # a standards body (ISO 4217) is an official source

# Broad-market / volatility index option roots - no single-industry
# underlying, so Industry is structurally NOT APPLICABLE (same rule as
# index futures). Anything not in this set is treated as a single-stock
# option and researched via the underlying ticker instead.
INDEX_OPTION_ROOTS = {
    "SPX", "SPXW", "NDX", "NDXP", "XND", "RUT", "RUTW", "MRUT",
    "VIX", "VIXW", "DJX", "OEX", "XEO", "XSP",
    "HSI", "HHI", "HSCEI", "MHI", "MCH",  # HKEX index option roots
    "N225", "K200",
}

# Unlike single-stock options (multi-listed across many OPRA exchanges, so
# there's no one "the" exchange), these broad-market index products are each
# proprietary to one exchange - a fact, not a guess. Only roots with a
# verified stable reference page are mapped; N225/K200 stay in
# INDEX_OPTION_ROOTS above (for the Industry rule) but are left out here.
CBOE_PROPRIETARY_ROOTS = {"SPX", "SPXW", "NDX", "NDXP", "XND", "RUT", "RUTW", "MRUT", "VIX", "VIXW", "DJX", "OEX", "XEO", "XSP"}
HKEX_INDEX_OPTION_ROOTS = {"HSI", "HHI", "HSCEI", "MHI", "MCH"}
INDEX_OPTION_MARKET = {
    **{root: "Cboe Options Exchange (CBOE)" for root in CBOE_PROPRIETARY_ROOTS},
    **{root: "Hong Kong Stock Exchange (HKEX)" for root in HKEX_INDEX_OPTION_ROOTS},
}
INDEX_OPTION_MARKET_SOURCE = {
    **{root: "https://www.cboe.com/tradable-products/product-list" for root in CBOE_PROPRIETARY_ROOTS},
    **{root: "https://www.hkex.com.hk/Products/Listed-Derivatives/Equity-Index?sc_lang=en" for root in HKEX_INDEX_OPTION_ROOTS},
}
INDEX_OPTION_MARKET_CONFIDENCE = "HIGH"  # which exchange created/lists these specific index products is a fixed fact

# A single-stock option's own listing venue, derived from the underlying
# stock's exchange. US options are multi-listed across many OPRA exchanges
# (no single answer), so only markets with one unambiguous options exchange
# are mapped - everything else is left for the AI pass.
OPTIONS_MARKET_MAP = {
    "Hong Kong Stock Exchange (HKEX)": "Hong Kong Stock Exchange (HKEX)",  # HKATS - HKEX is the sole HK options market
    "Tokyo Stock Exchange (TSE)": "Osaka Exchange (OSE)",  # JPX consolidated all listed derivatives onto OSE in 2014
}

# Globex-style futures symbols are always ROOT + one month letter + a 1-2
# digit year (e.g. MGCZ5 = MGC + Z(ec) + '5'). No lookup table needed to
# split them - just a regex anchored on the month-letter/year suffix.
FUTURES_MONTH_CODES = "FGHJKMNQUVXZ"
FUTURES_SYMBOL_RE = re.compile(rf"^([A-Z0-9]+)([{FUTURES_MONTH_CODES}])(\d{{1,2}})$")


class ResearchResult:
    __slots__ = ("name", "industry", "market", "source_url")

    def __init__(self, name=None, industry=None, market=None, source_url=None):
        self.name = name
        self.industry = industry
        self.market = market
        self.source_url = source_url


# --------------------------------------------------------------------------
# Symbol classification
# --------------------------------------------------------------------------

def is_hk_symbol(symbol: str, currency: str) -> bool:
    s = symbol.strip().upper()
    if s.endswith(".HK"):
        return True
    digits_only = re.sub(r"\D", "", s)
    if digits_only and digits_only == s:
        return True
    if (currency or "").strip().upper() == "HKD":
        return True
    return False


def etnet_code(symbol: str) -> str:
    digits = re.sub(r"\D", "", symbol)
    return digits.lstrip("0") or "0"


def yfinance_hk_symbol(symbol: str) -> str:
    digits = re.sub(r"\D", "", symbol)
    return digits.zfill(4) + ".HK"


# --------------------------------------------------------------------------
# etnet.com.hk scraper
# --------------------------------------------------------------------------

def fetch_etnet(symbol: str) -> ResearchResult | None:
    code = etnet_code(symbol)
    if not code or code == "0":
        return None
    url = f"https://www.etnet.com.hk/www/eng/stocks/realtime/quote_ci_brief.php?code={code}"
    try:
        resp = requests.get(url, headers=HTTP_HEADERS, timeout=HTTP_TIMEOUT)
        resp.raise_for_status()
    except requests.RequestException:
        return None

    text = resp.text
    if "error=1" in text or 'class="figureTable"' not in text:
        return None  # invalid/unknown code - etnet redirects to an error page

    soup = BeautifulSoup(text, "html.parser")

    name = None
    table = soup.find("table", class_="figureTable")
    if table:
        cell_texts = [td.get_text(strip=True) for td in table.find_all("td")]
        cell_texts = [t for t in cell_texts if t]
        if cell_texts:
            name = cell_texts[-1]  # logo cell + spacer cell + name cell

    if not name:
        return None

    industry = None
    bn_label = soup.find("td", string=lambda s: bool(s) and s.strip() == "Business Nature")
    if bn_label:
        value_td = bn_label.find_next_sibling("td")
        if value_td:
            industry = value_td.get_text(strip=True) or None

    return ResearchResult(
        name=name,
        industry=industry,
        market="Hong Kong Stock Exchange (HKEX)",
        source_url=url,
    )


# --------------------------------------------------------------------------
# yfinance (Yahoo Finance) lookup
# --------------------------------------------------------------------------

def fetch_yfinance(symbol: str) -> ResearchResult | None:
    if yf is None:
        return None
    try:
        info = yf.Ticker(symbol).get_info()
    except Exception:
        return None

    name = info.get("longName") or info.get("shortName")
    if not name:
        return None

    exch_key = (info.get("fullExchangeName") or info.get("exchange") or "").strip().lower()
    market = EXCHANGE_MAP.get(exch_key)
    industry = info.get("industry") or info.get("sector") or None

    return ResearchResult(
        name=name,
        industry=industry,
        market=market,
        source_url=f"https://finance.yahoo.com/quote/{symbol}/",
    )


# --------------------------------------------------------------------------
# Dispatch (with a small in-process cache so each unique symbol is only
# fetched once, no matter how many work-list lines reference it)
# --------------------------------------------------------------------------

def research_symbol(symbol: str, currency: str, cache: dict[str, ResearchResult | None]) -> ResearchResult | None:
    if symbol in cache:
        return cache[symbol]

    if is_hk_symbol(symbol, currency):
        result = fetch_etnet(symbol)
        if result is None:
            # fall back to yfinance in case etnet is missing/renamed this code
            result = fetch_yfinance(yfinance_hk_symbol(symbol))
    else:
        result = fetch_yfinance(symbol.strip())

    cache[symbol] = result
    return result


# --------------------------------------------------------------------------
# Forex - built from the static ISO 4217 table above, no network call
# --------------------------------------------------------------------------

def research_fx_name(symbol: str, cache: dict[str, str | None]) -> str | None:
    if symbol in cache:
        return cache[symbol]

    parts = symbol.strip().upper().split(".")
    result = None
    if len(parts) == 2:
        base_name = FX_CURRENCY_NAMES.get(parts[0])
        quote_name = FX_CURRENCY_NAMES.get(parts[1])
        if base_name and quote_name:
            result = f"{base_name}/{quote_name} Spot Forex Pair"

    cache[symbol] = result
    return result


# --------------------------------------------------------------------------
# Futures - CME-family (Globex) contracts only, via Yahoo's continuous-
# contract tickers. NOTE: CME Group's own website (cmegroup.com) actively
# blocks scripted requests (HTTP 403, "IP address blocked due to suspected
# web scraping") and its Terms of Use explicitly prohibit scraping, so it is
# never queried here. HKEX-listed index futures (MHI, HHI, HSI, ...) have no
# equivalent on Yahoo Finance and no code-based lookup on hkex.com.hk either
# (each product page has a hand-built URL, not a `?code=` parameter) - those
# fall through to the leftover CSV for the AI pass.
# --------------------------------------------------------------------------

def futures_root(symbol: str) -> str | None:
    m = FUTURES_SYMBOL_RE.match(symbol.strip().upper())
    return m.group(1) if m else None


def resolve_futures_root(symbol: str) -> str:
    """Options On Futures / Options (Future Style) rows give the bare
    product-line root with no month/year (e.g. "MES", "MHI") - unlike the
    Futures category itself, whose symbol always has a specific expiry
    (MESU5). Try stripping a month/year suffix first; if there isn't one,
    the whole symbol already is the root."""
    root = futures_root(symbol)
    return root if root else symbol.strip().upper()


def fetch_future(root: str) -> ResearchResult | None:
    if yf is None:
        return None
    yf_symbol = f"{root}=F"
    try:
        info = yf.Ticker(yf_symbol).get_info()
    except Exception:
        return None

    raw_name = info.get("shortName")
    if not raw_name:
        return None

    name = raw_name.split(",")[0].strip()  # drop the ",Mon-YYYY" expiry suffix
    if not re.search(r"Futures?$", name, re.IGNORECASE):
        # Yahoo's shortName field is a fixed width and silently truncates long
        # names (e.g. "MICRO E-MINI S&P 500 INDEX FUTU") - if it doesn't end
        # cleanly on "Future(s)", don't guess at the missing part.
        return None
    if name.lower().endswith("futures"):
        name = name[:-1]  # "Futures" -> "Future", matching the house style

    exch_key = (info.get("fullExchangeName") or info.get("exchange") or "").strip().lower()
    market = EXCHANGE_MAP.get(exch_key)

    return ResearchResult(
        name=name,
        industry=None,  # futures always get NOT APPLICABLE, handled by the caller
        market=market,
        source_url=f"https://finance.yahoo.com/quote/{yf_symbol}/",
    )


def research_future(symbol: str, cache: dict[str, ResearchResult | None]) -> ResearchResult | None:
    root = resolve_futures_root(symbol)
    if root in cache:
        return cache[root]
    result = fetch_future(root)
    cache[root] = result
    return result


# --------------------------------------------------------------------------
# CSV in / out
# --------------------------------------------------------------------------

def read_work_list(csv_path: Path) -> list[dict]:
    with csv_path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        missing = [c for c in REQUIRED_COLUMNS if c not in fieldnames]
        if missing:
            raise ValueError(
                f"{csv_path.name}: missing required column(s) {missing}; found header {fieldnames}"
            )
        rows = [dict(r) for r in reader]
    if not rows:
        raise ValueError(f"{csv_path.name}: no data rows found")
    return rows


def write_work_list_csv(rows: list[dict], path: Path) -> None:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=REQUIRED_COLUMNS)
    writer.writeheader()
    for row in rows:
        writer.writerow({k: row.get(k, "") for k in REQUIRED_COLUMNS})
    path.write_text(buf.getvalue(), encoding="utf-8")


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def filled_entry(row: dict, value: str, source_url: str, confidence: str) -> dict:
    return {
        "target_file": row["target_file"],
        "row_id": row["row_id"],
        "column": row["column"],
        "status": "FILLED",
        "value": value,
        "source_url": source_url,
        "confidence": confidence,
    }


def not_applicable_entry(row: dict) -> dict:
    # NOT APPLICABLE entries carry no value/source_url/confidence - the field
    # is structurally meaningless for this instrument (e.g. an exchange for
    # an OTC spot FX pair), not something that was researched and found empty.
    return {
        "target_file": row["target_file"],
        "row_id": row["row_id"],
        "column": row["column"],
        "status": "NOT APPLICABLE",
    }


def resolve_out_path(csv_path: Path, out_arg: str | None) -> Path | None:
    """Returns the patch JSON output path, or None if the chunk number can't
    be inferred and no explicit --out was given."""
    if out_arg:
        return Path(out_arg)
    chunk_match = re.search(r"work_list_chunk_(\w+)\.csv$", csv_path.name)
    if chunk_match is None:
        return None
    return csv_path.parent / f"patch_work_list_chunk_{chunk_match.group(1)}.json"


def process_file(csv_path: Path, out_path: Path, delay: float) -> None:
    try:
        rows = read_work_list(csv_path)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return

    print(f"{csv_path.name}: {len(rows)} work-list line(s)")

    stock_cache: dict[str, ResearchResult | None] = {}
    fx_cache: dict[str, str | None] = {}
    futures_cache: dict[str, ResearchResult | None] = {}
    entries: list[dict] = []
    leftover: list[dict] = []
    skip_counts = {"asset_category": 0, "column": 0, "no_data": 0, "field_missing": 0}

    for row in rows:
        asset_category = (row.get("asset_category") or "").strip().lower()
        column = row.get("column", "")
        symbol = row.get("symbol", "")
        currency = row.get("currency", "")

        if asset_category == "stocks":
            if column not in TARGET_COLUMNS:
                skip_counts["column"] += 1
                leftover.append(row)
                continue

            already_cached = symbol in stock_cache
            result = research_symbol(symbol, currency, stock_cache)
            if not already_cached:
                time.sleep(delay)

            if result is None:
                skip_counts["no_data"] += 1
                leftover.append(row)
                continue

            if column in PRODUCT_NAME_COLUMNS:
                value = result.name
            elif column in MARKET_COLUMNS:
                value = result.market
            else:  # INDUSTRY_COLUMNS
                value = result.industry

            if not value:
                skip_counts["field_missing"] += 1
                leftover.append(row)
                continue

            entries.append(filled_entry(row, value, result.source_url, PORTAL_CONFIDENCE))

        elif asset_category == "forex":
            # Market/Exchange and Industry are structurally NOT APPLICABLE for
            # a spot FX pair - no lookup needed either way.
            if column in MARKET_COLUMNS or column in INDUSTRY_COLUMNS:
                entries.append(not_applicable_entry(row))
                continue

            if column not in PRODUCT_NAME_COLUMNS:
                skip_counts["column"] += 1
                leftover.append(row)
                continue

            value = research_fx_name(symbol, fx_cache)
            if not value:
                skip_counts["no_data"] += 1
                leftover.append(row)
                continue

            entries.append(filled_entry(row, value, FX_SOURCE_URL, FX_CONFIDENCE))

        elif asset_category in ("futures", "options on futures", "options (future style)"):
            # An option on a future trades on the exact same exchange as
            # that future (unlike an equity option, futures options are
            # never multi-listed), and its underlying is never a single
            # company either way - so all three of these categories share
            # identical handling once the product-line root is resolved.
            # No single-industry underlying for a futures contract, ever.
            if column in INDUSTRY_COLUMNS:
                entries.append(not_applicable_entry(row))
                continue

            if column not in (PRODUCT_NAME_COLUMNS | MARKET_COLUMNS):
                skip_counts["column"] += 1
                leftover.append(row)
                continue

            root = resolve_futures_root(symbol)
            already_cached = root in futures_cache
            result = research_future(symbol, futures_cache)
            if not already_cached:
                time.sleep(delay)

            if result is None:
                skip_counts["no_data"] += 1
                leftover.append(row)
                continue

            value = result.name if column in PRODUCT_NAME_COLUMNS else result.market
            if not value:
                skip_counts["field_missing"] += 1
                leftover.append(row)
                continue

            entries.append(filled_entry(row, value, result.source_url, PORTAL_CONFIDENCE))

        elif asset_category == "equity and index options":
            if column not in TARGET_COLUMNS:
                skip_counts["column"] += 1
                leftover.append(row)
                continue

            sym_upper = symbol.strip().upper()
            is_index = sym_upper in INDEX_OPTION_ROOTS

            if column in INDUSTRY_COLUMNS:
                if is_index:
                    # Broad-market/volatility index - no single-industry
                    # underlying, structurally NOT APPLICABLE, no lookup needed.
                    entries.append(not_applicable_entry(row))
                    continue
                value_field = "industry"

            elif column in MARKET_COLUMNS:
                if is_index:
                    option_market = INDEX_OPTION_MARKET.get(sym_upper)
                    if option_market:
                        entries.append(filled_entry(
                            row, option_market,
                            INDEX_OPTION_MARKET_SOURCE[sym_upper],
                            INDEX_OPTION_MARKET_CONFIDENCE,
                        ))
                    else:
                        # e.g. N225/K200 - no verified single-exchange citation
                        skip_counts["no_data"] += 1
                        leftover.append(row)
                    continue
                value_field = "market"  # underlying's exchange, mapped below

            else:  # PRODUCT_NAME_COLUMNS
                if is_index:
                    # No index-name table (e.g. SPX -> "S&P 500 Index") was
                    # asked for - leave index-root Product Name to the AI pass.
                    skip_counts["no_data"] += 1
                    leftover.append(row)
                    continue
                value_field = "name"

            # Single-stock option: same underlying-company lookup as Stocks
            # (shares the stock cache, since the same ticker may also show
            # up on a plain Stocks row in the same work list).
            already_cached = symbol in stock_cache
            result = research_symbol(symbol, currency, stock_cache)
            if not already_cached:
                time.sleep(delay)

            if result is None:
                skip_counts["no_data"] += 1
                leftover.append(row)
                continue

            if value_field == "market":
                # Market/Exchange for the OPTION, not the underlying: only
                # emit it where a single options exchange is unambiguous
                # (HK, Japan). US options are multi-listed via OPRA - no
                # single answer, so those fall through to the leftover CSV.
                value = OPTIONS_MARKET_MAP.get(result.market) if result.market else None
            else:
                value = getattr(result, value_field)

            if not value:
                skip_counts["field_missing"] += 1
                leftover.append(row)
                continue

            entries.append(filled_entry(row, value, result.source_url, PORTAL_CONFIDENCE))

        else:
            skip_counts["asset_category"] += 1
            leftover.append(row)

    run_timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    patch = {
        "patch_version": "1.0",
        "patch_type": "fact",
        "generated_at": run_timestamp,
        "entries": entries,
    }

    out_path.write_text(json.dumps(patch, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Rewrite the input file in place so it holds only what's left for AI -
    # every filled (row_id, column) pair is dropped from it. The same data
    # still lives in out_path, nothing is lost.
    filled_before = len(rows) - len(leftover)
    write_work_list_csv(leftover, csv_path)

    stock_resolved = sum(1 for v in stock_cache.values() if v is not None)
    fx_resolved = sum(1 for v in fx_cache.values() if v is not None)
    futures_resolved = sum(1 for v in futures_cache.values() if v is not None)
    print(
        f"  stock symbols: {len(stock_cache)} ({stock_resolved} resolved) | "
        f"fx pairs: {len(fx_cache)} ({fx_resolved} resolved) | "
        f"futures roots: {len(futures_cache)} ({futures_resolved} resolved)"
    )
    print(f"Wrote {out_path} ({len(entries)} entries: FILLED + NOT APPLICABLE)")
    print(f"Rewrote {csv_path} in place: removed {filled_before} filled row(s), {len(leftover)} left for AI ({skip_counts['asset_category']} asset category not covered, {skip_counts['column']} unrecognized column, {skip_counts['no_data']} symbol not found, {skip_counts['field_missing']} field missing)")


def main() -> None:
    script_dir = Path(__file__).resolve().parent

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "work_list_csv",
        nargs="?",
        default=None,
        help="Path to a single work_list_chunk_XX.csv. Omit to auto-discover every "
        "work_list_chunk_*.csv in --dir instead (useful for the VS Code Run button).",
    )
    parser.add_argument("--out", default=None, help="Output patch JSON path (only valid with a single explicit work_list_csv)")
    parser.add_argument("--delay", type=float, default=0.3, help="Seconds to sleep between HTTP requests (politeness delay, default 0.3)")
    parser.add_argument(
        "--dir",
        default=str(script_dir),
        help="Directory to auto-discover work_list_chunk_*.csv in when no work_list_csv is given (default: this script's own folder)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="In auto-discover mode, reprocess chunks even if a patch_work_list_chunk_*.json already exists next to them",
    )
    args = parser.parse_args()

    if args.work_list_csv:
        csv_path = Path(args.work_list_csv)
        if not csv_path.exists():
            print(f"ERROR: {csv_path} not found", file=sys.stderr)
            sys.exit(1)
        out_path = resolve_out_path(csv_path, args.out)
        if out_path is None:
            print(
                f"ERROR: cannot infer the chunk number from '{csv_path.name}' "
                "(expected work_list_chunk_XX.csv) - pass --out explicitly",
                file=sys.stderr,
            )
            sys.exit(1)
        process_file(csv_path, out_path, args.delay)
        return

    # Auto-discover mode: no path given (e.g. the VS Code Run button).
    search_dir = Path(args.dir)
    # (the *.leftover.csv exclusion is a leftover of an older version of this
    # script that wrote a separate leftover file - kept as a defensive filter
    # in case one is still lying around from before)
    candidates = sorted(
        p for p in search_dir.glob("work_list_chunk_*.csv") if not p.name.endswith(".leftover.csv")
    )
    if not candidates:
        print(
            f"ERROR: no work_list_chunk_*.csv found in {search_dir} - "
            "pass a path explicitly, e.g. python filler_scrape.py work_list_chunk_03.csv",
            file=sys.stderr,
        )
        sys.exit(1)

    print(f"Auto-discover mode: found {len(candidates)} file(s) in {search_dir}")
    processed = 0
    for csv_path in candidates:
        out_path = resolve_out_path(csv_path, None)
        if out_path is None:
            print(f"  skipping {csv_path.name}: cannot infer chunk number", file=sys.stderr)
            continue

        if out_path.exists() and not args.force:
            print(f"  skipping {csv_path.name}: {out_path.name} already exists (use --force to redo)")
            continue

        process_file(csv_path, out_path, args.delay)
        processed += 1

    if processed == 0:
        print("Nothing to do (everything already processed - use --force to redo).")


if __name__ == "__main__":
    main()