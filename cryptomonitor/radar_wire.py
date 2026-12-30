"""Independent market wire. No I/O on import or on the HTTP request path."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import suppress
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import hashlib, json, math, os, re, sqlite3, ssl, threading, time, unicodedata
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit, urlunsplit, parse_qsl, urlencode
from urllib.request import (
    Request,
    build_opener,
    HTTPSHandler,
    HTTPRedirectHandler,
    ProxyHandler,
)
import xml.etree.ElementTree as ET
from .terminal_bridge import read_1bin_farmer
from .wire_desk import build_hub, tag_news

DAY = 86400
CG = "https://api.coingecko.com/api/v3/"
LL = "https://api.llama.fi/"
SL = "https://stablecoins.llama.fi/"
RSS = dict(
    zerohedge="https://cms.zerohedge.com/fullrss2.xml",
    rekt="https://rekt.news/rss/feed.xml",
    cointelegraph="https://cointelegraph.com/rss",
    block="https://www.theblock.co/rss.xml",
    decrypt="https://decrypt.co/feed",
    defiant="https://thedefiant.io/api/feed",
    coindesk="https://www.coindesk.com/arc/outboundfeeds/rss/",
)
YAHOO = dict(
    tnx="^TNX",
    tyx="^TYX",
    dxy="DX-Y.NYB",
    vix="^VIX",
    gold="GC=F",
    oil="CL=F",
    ihsg="^JKSE",
    usdidr="USDIDR=X",
    nvda="NVDA",
)
SOURCES = {
    "cg_markets": (
        300,
        CG
        + "coins/markets?vs_currency=usd&order=market_cap_desc&per_page=250&page=1&sparkline=true&price_change_percentage=7d,30d",
    ),
    "cg_sectors": (1800, CG + "coins/categories?order=market_cap_desc"),
    "cg_global": (600, CG + "global"),
    "cg_btc90": (
        3600,
        CG + "coins/bitcoin/market_chart?vs_currency=usd&days=90&interval=daily",
    ),
    "fng": (3600, "https://api.alternative.me/fng/?limit=90"),
    "llama_fees": (
        1800,
        LL
        + "overview/fees?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true",
    ),
    "llama_dexs": (
        1800,
        LL
        + "overview/dexs?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true",
    ),
    "llama_stables": (1800, SL + "stablecoins?includePrices=false"),
    "llama_stable_chart": (3600, SL + "stablecoincharts/all"),
    "llama_protocols": (1800, LL + "protocols"),
    "llama_hacks": (3600, LL + "hacks"),
    "llama_yields": (21600, "https://yields.llama.fi/pools"),
    "hl_perps": (120, "https://api.hyperliquid.xyz/info"),
    "poly_crypto": (
        600,
        "https://gamma-api.polymarket.com/events?tag_slug=crypto&closed=false&order=volume24hr&ascending=false&limit=50",
    ),
    **{
        "dvol_" + s: (
            600,
            "https://www.deribit.com/api/v2/public/get_volatility_index_data?currency="
            + s.upper()
            + "&resolution=3600",
        )
        for s in ("btc", "eth")
    },
    **{
        "yahoo_" + k: (
            300,
            "https://query1.finance.yahoo.com/v8/finance/chart/"
            + quote(v)
            + "?range=6mo&interval=1d",
        )
        for k, v in YAHOO.items()
    },
    **{"rss_" + k: (600 if k == "rekt" else 300, v) for k, v in RSS.items()},
}
# CoinGecko mencampur narasi dengan portofolio VC, tema meme, dan kelompok "semua koin".
NOT_SECTOR = re.compile(
    r"portfolio|ecosystem|holdings|binance|coinlist|index|themed|inspired|affiliated|made in|securities|"
    r"stablecoin|synthetic dollar|yield-bearing|proof of|smart contract platform|fork|boy.s club|"
    r"\btokenized (assets|gold|commodit|treasur|money|credit)|real world assets",
    re.I,
)
TVL_SKIP = {
    "CEX", "Chain", "Liquid Staking", "Bridge", "Canonical Bridge", "Restaking", "Liquid Restaking",
    "Stablecoin Issuer", "Stablecoin Wrapper", "Staking Pool", "Risk Curators",
}
BLUE_CHIP = {
    "aave-v3", "sky-lending", "morpho-blue", "compound-v3", "spark-savings", "sparklend", "maple",
    "fluid-lending", "euler-v2", "kamino-lend", "jupiter-lend", "hyperlend-pooled", "ethena-usde",
}
BREADTH_COINS = 200
SCHEMA = """CREATE TABLE IF NOT EXISTS radar_cache(
source TEXT PRIMARY KEY,payload TEXT,fetched_at INTEGER,attempted_at INTEGER NOT NULL,
ok INTEGER NOT NULL CHECK(ok IN (0,1)),error TEXT,failures INTEGER NOT NULL DEFAULT 0,
retry_after INTEGER,schema_version INTEGER NOT NULL DEFAULT 1)"""


def ssl_context():
    ctx = ssl.create_default_context()
    try:
        import certifi

        ctx.load_verify_locations(certifi.where())
    except (ImportError, OSError, ValueError):
        pass
    return ctx


def same_origin(headers):
    try:
        raw = headers.get("Origin", "")
        if hasattr(headers, "get_all") and any(
            len(headers.get_all(k, [])) != 1 for k in ("Host", "Origin")
        ):
            return False
        origin = urlsplit(raw)
        _ = origin.port
        return (
            origin.scheme in ("http", "https")
            and bool(origin.hostname)
            and origin.username is None
            and raw == f"{origin.scheme}://{origin.netloc}"
            and origin.netloc.lower() == headers.get("Host", "").lower()
            and not re.search(r"[\s\\,]", raw)
            and headers.get("Sec-Fetch-Site", "").lower() != "cross-site"
        )
    except ValueError:
        return False


def url(value):
    try:
        if not isinstance(value, str) or re.search(r"[\x00-\x20\\]", value):
            return None
        u = urlsplit(value)
        if u.scheme in ("http", "https") and u.hostname and u.username is None:
            return urlunsplit(
                (
                    u.scheme,
                    u.netloc,
                    u.path,
                    urlencode(
                        [
                            (k, v)
                            for k, v in parse_qsl(u.query)
                            if not k.lower().startswith(("utm_", "fbclid", "gclid"))
                        ]
                    ),
                    "",
                )
            )
    except ValueError:
        pass
    return None


def num(x):
    try:
        y = float(x)
        if math.isfinite(y):
            return y
    except (ValueError, TypeError, OverflowError):
        pass


def pct(a, b):
    if a is not None and b:
        return (a / b - 1) * 100


def timestamp(x):
    for parser in (parsedate_to_datetime, datetime.fromisoformat):
        with suppress(Exception):
            d = parser(x)
            return int((d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp())


def rss(raw, key):
    if b"\0" in raw or re.search(rb"<!DOCTYPE|<!ENTITY", raw, re.I):
        raise ValueError
    items = []
    for node in ET.fromstring(raw).iter():
        if node.tag.split("}")[-1] not in ("entry", "item"):
            continue
        fields = {
            c.tag.split("}")[-1]: c.attrib.get("href") or c.text or "" for c in node
        }
        title = " ".join(re.sub("<[^>]*>", "", fields.get("title", "")).split())[:350]
        if title:
            items.append(
                dict(
                    title=title,
                    url=url(fields.get("link")),
                    source=key[4:],
                    published_at=timestamp(
                        fields.get("pubDate")
                        or fields.get("published")
                        or fields.get("updated")
                    ),
                )
            )
    return items[:80]


ASSETS = {
    "BTC": "btc|bitcoin",
    "ETH": "eth|ethereum|ether",
    "SOL": "sol|solana",
    "HYPE": "hype|hyperliquid",
    "Hyperliquid": "hyperliquid",
    "Meteora": "meteora",
    "IHSG": "ihsg|jkse",
    "^TNX": "tnx|treasury|yields?|10.y",
}
CATEGORIES = {
    "SECURITY": "hack|exploit|stolen|breach|drain|phish|scam|attack",
    "IHSG": "ihsg|jkse|rupiah|indonesia",
    "REGULASI": r"\bsec\b|regulat|lawsuit|ban\b|cftc|legal|senate",
    "DEFI": "defi|dex|stablecoin|yield farm|meteora|hyperliquid|aave|uniswap",
    "INSTITUSI": "etf|blackrock|strategy|institution|bank|bitcoin|ethereum|crypto|solana|btc|eth\\b",
}


ZH_MARKET_RE = re.compile(
    r"\b(fed|fomc|powell|ecb|boj|pboc|rate|rates|yield|yields|treasury|treasuries|bond|bonds|"
    r"inflation|cpi|pce|ppi|gdp|payroll|jobs|unemployment|recession|tariff|tariffs|trade war|"
    r"dollar|dxy|yen|yuan|euro|fx|vix|gold|silver|oil|wti|brent|opec|copper|commodit|"
    r"stock|stocks|equit|s&p|sp500|nasdaq|dow|wall street|nvda|nvidia|ai capex|earnings|"
    r"bank|banks|banking|credit|debt|deficit|liquidity|repo|qe|qt|stimulus|default|"
    r"crypto|bitcoin|btc|ethereum|eth|solana|sol|hype|hyperliquid|defi|stablecoin|etf|"
    r"sec|cftc|sanction|sanctions|china|taiwan|iran|russia|hormuz|suez|energy|nuclear|geopolit)\b",
    re.I,
)


def headlines(rows, now):
    out = []
    for r in sorted(
        rows, key=lambda x: (x["stale"], -(x["published_at"] or 0), x["source"])
    ):
        title = unicodedata.normalize("NFKC", r["title"]).casefold()
        if r.get("source") == "zerohedge" and not ZH_MARKET_RE.search(title):
            continue
        tokens = set(
            re.findall(
                r"\w+",
                re.sub(
                    r"\s+[-|–]\s+(coindesk|decrypt|cointelegraph|the block)$", "", title
                ),
            )
        ) - set("a an the is of to and in on for".split())
        if not tokens:
            continue
        assets = [
            k for k, v in ASSETS.items() if re.search(r"\b(?:" + v + r")\b", title)
        ]
        numbers = re.findall(r"\d+(?:[.,]\d+)*%?", title)
        for t, n, item in out:
            if (r["url"] and r["url"] == item["url"]) or (
                n == numbers
                and item["assets"] == assets
                and (
                    tokens == t
                    or min(len(t), len(tokens)) >= 5
                    and len(t & tokens) / len(t | tokens) >= 0.72
                )
            ):
                if r["source"] not in item["sources"]:
                    item["sources"].append(r["source"])
                    if len(item["sources"]) == 2:
                        item["relevance"] = min(100, item["relevance"] + 5)
                break
        else:
            cat = next(
                (k for k, v in CATEGORIES.items() if re.search(v, title)), "MAKRO"
            )
            recent = not r["stale"] and 0 <= now - (r["published_at"] or 0) <= 3600
            material = cat in ("SECURITY", "REGULASI") or bool(
                re.search("rate cut|rate hike|default|liquidat|emergency", title)
            )
            score = (
                30 * bool(assets)
                + 20 * bool({"Hyperliquid", "Meteora"} & set(assets))
                + 20 * material
                + 15 * (cat == "MAKRO")
                + 10 * recent
            )
            out.append(
                (
                    tokens,
                    numbers,
                    dict(
                        r,
                        id=hashlib.sha256(title.encode()).hexdigest()[:16],
                        category=cat,
                        assets=assets,
                        sources=[r["source"]],
                        breaking=recent and material,
                        relevance=score,
                    ),
                )
            )
    return sorted(
        (i for _, _, i in out),
        key=lambda i: (i["breaking"], (i["published_at"] or 0) + i["relevance"] * 60),
        reverse=True,
    )[:150]


def predictions(events):
    ladders = {s: [] for s in ("BTC", "ETH", "SOL")}
    top = []
    for e in events:
        title = e["title"]
        link = url("https://polymarket.com/event/" + e["slug"])
        expiry = timestamp(e.get("endDate"))
        outcomes = []
        for m in e.get("markets", []):
            if m.get("closed"):
                continue

            def array(k):
                v = m.get(k, [])
                return json.loads(v) if isinstance(v, str) else v

            with suppress(ValueError, TypeError, IndexError, AttributeError):
                i = [x.lower() for x in array("outcomes")].index("yes")
                p = float(array("outcomePrices")[i]) * 100
                if not 0 <= p <= 100:
                    continue
                label = m.get("groupItemTitle") or m.get("question", "")
                outcomes.append(dict(label=label, probability_pct=p))
                q = (label + " " + m.get("question", "") + " " + title).lower()
                asset = next(
                    (s for s in ladders if re.search(r"\b(" + ASSETS[s] + r")\b", q)),
                    None,
                )
                hit = re.search(
                    r"(?:\$|↑|↓|above |below |reach |dip to )\s*([\d,]+(?:\.\d+)?)\s*(k)?",
                    q,
                )
                end = timestamp(m.get("endDate")) or expiry
                if not (
                    asset
                    and hit
                    and end
                    and re.search(
                        r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b(?!\s+\d{1,2}\b)|this month|monthly",
                        title.lower(),
                    )
                ):
                    continue
                direction = next(
                    (
                        d
                        for d, pattern in [
                            ("below", "below|under"),
                            ("above", "above|over"),
                            ("touch", "reach|hit|dip|↑|↓|touch"),
                        ]
                        if re.search(pattern, q)
                    ),
                    None,
                )
                if direction:
                    ladders[asset].append(
                        dict(
                            asset=asset,
                            strike=float(hit[1].replace(",", ""))
                            * (1000 if hit[2] else 1),
                            direction=direction,
                            expiry=end,
                            probability_pct=p,
                            event=title,
                            url=link,
                        )
                    )
        top.append(
            dict(
                title=title,
                volume_24h=num(e.get("volume24hr")),
                expiry=expiry,
                url=link,
                outcomes=outcomes,
            )
        )
    for rows in ladders.values():
        rows.sort(key=lambda x: (x["expiry"], x["event"], x["strike"]))
    return dict(ladders=ladders, events=top[:10]) if top else None


def delta(history, days, percent=False):
    last = history[-1]
    target = last["ts"] - days * DAY
    old = next(
        (
            r["value"]
            for r in reversed(history)
            if target - (DAY if percent else 3600) <= r["ts"] <= target
        ),
        None,
    )
    if old is not None:
        return pct(last["value"], old) if percent else last["value"] - old


def normalize(k, x, now):
    if k == "cg_markets":
        stable = set(
            "USDT USDC USDS USDE DAI USD1 PYUSD USDF USDD USDT0 FDUSD BUSD TUSD USDP GHO FRAX USDS SUSD SUSDS SUSDE USYC RLUSD USDG USDB USD0 USDY EURC USDC.E USDTB USDH USR USDM USDCX USDX USDU USDFL UXD".split()
        )
        return [
            dict(
                id=r["id"],
                symbol=r["symbol"].upper(),
                name=r["name"],
                price=num(r["current_price"]),
                market_cap=num(r.get("market_cap")),
                volume_24h=num(r.get("total_volume")),
                change_24h_pct=num(r.get("price_change_percentage_24h")),
                change_7d_pct=num(r.get("price_change_percentage_7d_in_currency")),
                change_30d_pct=num(r.get("price_change_percentage_30d_in_currency")),
                from_ath_pct=num(r.get("ath_change_percentage")),
                sparkline=[
                    num(v) for v in (r.get("sparkline_in_7d") or {}).get("price", [])
                ],
            )
            for r in x
            if r["symbol"].upper() not in stable
            and num(r.get("current_price")) is not None
            and not (
                abs(float(r["current_price"]) - 1) < 0.02
                and abs(num(r.get("price_change_percentage_7d_in_currency")) or 0) < 1.5
                and r["symbol"].upper() not in {"BTC", "HYPE", "SOL", "ETH"}
            )
        ][:BREADTH_COINS]
    if k == "cg_sectors":
        rows, groups = [], set()
        for r in sorted(x, key=lambda r: -(num(r.get("market_cap")) or 0)):
            change = num(r.get("market_cap_change_24h"))
            # Lonjakan di atas 40% sehari hampir selalu koin baru masuk daftar, bukan harga.
            if (num(r.get("market_cap")) or 0) < 1e9 or change is None or abs(change) > 40:
                continue
            top = tuple(sorted(r.get("top_3_coins_id") or [])) or (r["name"],)
            if NOT_SECTOR.search(r["name"]) or top in groups:
                continue
            groups.add(top)
            rows.append(
                dict(name=r["name"], change_24h_pct=change, market_cap=num(r["market_cap"]))
            )
        return sorted(rows, key=lambda r: -r["change_24h_pct"])
    if k == "cg_global":
        d = x["data"]
        return dict(
            market_cap=float(d["total_market_cap"]["usd"]),
            volume_24h=num(d.get("total_volume", {}).get("usd")),
            btc_dominance_pct=num(d.get("market_cap_percentage", {}).get("btc")),
            market_cap_change_24h_pct=num(
                d.get("market_cap_change_percentage_24h_usd")
            ),
        )
    if k == "cg_btc90":
        return [dict(ts=int(t / 1000), value=float(v)) for t, v in x["prices"][-90:]]
    if k == "fng":
        return sorted(
            [dict(ts=int(r["timestamp"]), value=int(r["value"])) for r in x["data"]],
            key=lambda r: r["ts"],
        )[-90:]
    if k == "llama_stable_chart":
        return [
            dict(ts=int(r["date"]), value=float(r["totalCirculatingUSD"]["peggedUSD"]))
            for r in x[-180:]
        ]
    if k == "llama_stables":
        return [
            dict(
                name=r["name"],
                symbol=r["symbol"],
                supply=v,
                change_7d_pct=pct(
                    v, num((r.get("circulatingPrevWeek") or {}).get("peggedUSD"))
                ),
                change_30d_pct=pct(
                    v, num((r.get("circulatingPrevMonth") or {}).get("peggedUSD"))
                ),
            )
            for r in x["peggedAssets"]
            if (v := num(r["circulating"].get("peggedUSD")))
        ]
    if k == "llama_hacks":
        if not isinstance(x, list):
            raise ValueError
        return sorted(
            [
                dict(
                    name=r["name"],
                    ts=int(r["date"]),
                    amount_usd=num(r.get("amount")),
                    chain=str(r.get("chain") or ""),
                    technique=r.get("technique") or r.get("classification"),
                    url=url(r.get("link")),
                )
                for r in x
                if int(r["date"]) >= now - 120 * DAY
            ],
            key=lambda r: -r["ts"],
        )
    if k == "llama_yields":
        rows = []
        for r in x["data"]:
            apy, tvl = num(r.get("apy")), num(r.get("tvlUsd"))
            if not r.get("stablecoin") or r.get("ilRisk") != "no" or r.get("outlier"):
                continue
            if apy is None or not 0 < apy < 40 or (tvl or 0) < 50e6:
                continue
            tier = "tinggi" if apy >= 12 else "besar" if r["project"] in BLUE_CHIP else "menengah"
            rows.append(
                dict(
                    project=r["project"],
                    symbol=r["symbol"],
                    chain=r["chain"],
                    tier=tier,
                    apy=apy,
                    apy_30d=num(r.get("apyMean30d")),
                    tvl=tvl,
                    url=url("https://defillama.com/yields/pool/" + quote(str(r["pool"]), safe="")),
                )
            )
        rows.sort(key=lambda r: -r["apy"])
        return [r for t in ("besar", "menengah", "tinggi") for r in [r for r in rows if r["tier"] == t][:6]]
    if k == "llama_protocols":
        rows = [
            dict(
                name=r["name"],
                category=r.get("category"),
                chain=r.get("chain"),
                tvl=v,
                change_1d_pct=num(r.get("change_1d")),
                change_7d_pct=num(r.get("change_7d")),
                listed_at=num(r.get("listedAt")),
            )
            for r in x
            if (v := num(r.get("tvl"))) is not None
            and v >= 75e6
            and r.get("category") not in TVL_SKIP
        ]
        # Di atas 500% seminggu biasanya cara hitung DefiLlama yang berubah.
        rows = [r for r in rows if abs(r["change_7d_pct"] or 0) < 500]
        return sorted(rows, key=lambda r: -(r["change_7d_pct"] or 0))[:20]
    if k in ("llama_fees", "llama_dexs"):
        field = "fees" if k == "llama_fees" else "volume"
        rows = [
            dict(
                name=r["name"],
                category=r.get("category"),
                change_7d_pct=num(r.get("change_7dover7d")),
                **{
                    field + "_24h": v,
                    field + "_7d": num(r.get("total7d")),
                    field + "_30d": num(r.get("total30d")),
                },
            )
            for r in x["protocols"]
            if (v := num(r.get("total24h"))) is not None and r.get("category") != "Chain"
        ]
        rows.sort(key=lambda r: (-(r[field + "_7d"] or 0), -r[field + "_24h"]))
        return dict(
            total_7d=num(x.get("total7d")),
            change_7d_pct=num(x.get("change_7dover7d")),
            rows=rows[:20],
        )
    if k == "hl_perps":
        rows = []
        for a, r in zip(x[0]["universe"], x[1], strict=True):
            if a.get("isDelisted"):
                continue
            mark = float(r["markPx"])
            rows.append(
                dict(
                    symbol=a["name"],
                    mark=mark,
                    change_24h_pct=pct(mark, num(r.get("prevDayPx"))),
                    funding_apr_pct=float(r["funding"]) * 876000,
                    oi_usd=float(r["openInterest"]) * mark,
                    volume_24h_usd=num(r.get("dayNtlVlm")),
                    premium_pct=None
                    if r.get("premium") is None
                    else float(r["premium"]) * 100,
                )
            )
        return sorted(rows, key=lambda r: -r["oi_usd"])[:20]
    if k == "poly_crypto":
        return predictions(x)
    if k.startswith("dvol_"):
        h = [dict(ts=int(r[0] / 1000), value=float(r[4])) for r in x["result"]["data"]]
        return dict(
            value=h[-1]["value"],
            delta_24h=delta(h, 1),
            delta_7d=delta(h, 7),
            as_of=h[-1]["ts"],
            history=h,
        )
    if k.startswith("yahoo_"):
        d = x["chart"]["result"][0]
        meta = d["meta"]
        closes = [v for v in d["indicators"]["quote"][0]["close"] if v is not None]
        history = [
            dict(ts=ts, value=c)
            for ts, c in zip(d.get("timestamp") or [], d["indicators"]["quote"][0]["close"])
            if c is not None
        ]
        v = float(meta["regularMarketPrice"])
        return dict(
            value=v,
            change_pct=pct(
                v, closes[-2] if len(closes) > 1 else num(meta.get("previousClose"))
            ),
            as_of=meta.get("regularMarketTime"),
            history=history[-90:],
        )


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(k):
    now = int(time.time())
    address = SOURCES[k][1]
    if k.startswith("dvol_"):
        address += (
            f"&start_timestamp={(now - 8 * DAY) * 1000}&end_timestamp={now * 1000}"
        )
    data = b'{"type":"metaAndAssetCtxs"}' if k == "hl_perps" else None
    req = Request(
        address,
        data,
        {
            "User-Agent": "Mozilla/5.0 (compatible; MarketWire/1.0)",
            "Content-Type": "application/json",
        },
    )
    limit = 2_000_000 if k.startswith("rss_") else 48_000_000
    with build_opener(HTTPSHandler(context=ssl_context()), NoRedirect()).open(
        req, timeout=8
    ) as response:
        raw = response.read(limit + 1)
    if len(raw) > limit:
        raise ValueError
    payload = (
        rss(raw, k) if k.startswith("rss_") else normalize(k, json.loads(raw), now)
    )
    if not payload and not (k == "llama_hacks" and payload == []):
        raise ValueError
    json.dumps(payload, allow_nan=False)
    return payload


def desk_data(s, pulse, farmer):
    assets = (s.get("core") or {}).get("assets") or {}
    holdings = s.get("holdings") or {}
    b = s.get("bond_regime") or {}
    v = s.get("venue_safety") or {}
    h = s.get("ihsg") or {}
    terms = s.get("terminals") or {}
    lp = terms.get("lp_terminal") or {}
    alpha = terms.get("lp_alpha") or {}
    dca, rev = {}, {}
    for sym in ("BTC", "HYPE"):
        a = assets.get(sym) or holdings.get(sym) or {}
        z = a.get("top_zone") or {}
        dca[sym] = dict(
            asset=sym,
            multiplier=a.get("v2_mult"),
            label=a.get("cycle_zone"),
            invalidated=a.get("invalidated"),
            zones=[
                dict(low=zone.get("low"), high=zone.get("high"))
                for field in ("dca_zone_1", "dca_zone_2")
                if (zone := (holdings.get(sym) or {}).get(field))
            ],
        )
        rev[sym] = dict(
            asset=sym,
            status=a.get("rev_label"),
            entry_low=z.get("low"),
            entry_high=z.get("high"),
        )
    venues = {
        r["name"]: dict(
            name=r["name"],
            status=r.get("severity"),
            tvl=(r.get("tvl") or {}).get("tvl_usd"),
            peg=v.get("usdc_price"),
            requires_attention=r.get("severity") in ("WARNING", "CRITICAL"),
        )
        for r in v.get("venues") or []
    }
    watch = {
        r["symbol"]: dict(
            symbol=r["symbol"], price=r.get("price"), change_pct=r.get("change_1d")
        )
        for r in h.get("bigcaps") or []
    }
    index = h.get("ihsg") or {}
    ready = h.get("readiness") or {}
    watch["IHSG"] = dict(
        symbol="IHSG",
        price=index.get("price"),
        change_pct=index.get("change_1d"),
        status=ready.get("verdict"),
        score=ready.get("score"),
    )
    chains = {
        k: (c.get("activity") or {}).get("active_lps")
        for k, c in (pulse.get("chains") or {}).items()
        if k in ("rh", "elysium", "solana")
    }
    return dict(
        available=bool(s),
        as_of=s.get("generated_at"),
        dca=dca,
        reversal=rev,
        bond=dict(
            regime=b.get("label"), yield_10y=b.get("us10y"), yield_30y=b.get("us30y")
        ),
        venue=venues,
        venue_status=v.get("overall_status"),
        usdc=v.get("usdc_price"),
        farmer=farmer,
        lp=dict(
            available=bool(lp.get("connected")),
            mode=(holdings.get("SOL") or {}).get("lp_stance")
            or b.get("lp_range_advice"),
            active=lp.get("running_now"),
            requires_attention=bool(lp.get("tx_fail_24h")),
            failures=lp.get("tx_fail_24h"),
            alpha=alpha.get("net_alpha_usd"),
            pulse=chains,
            pulse_at=pulse.get("generated_at"),
        ),
        ihsg=watch,
        catalysts=[
            dict(
                id=c.get("id"),
                title=c.get("title"),
                when=c.get("when_label"),
                detail=c.get("detail"),
                impact=c.get("tag"),
            )
            for c in s.get("catalysts") or []
        ],
    )


def morning(tape, d):
    evidence = []

    def fact(k, v, unit="", src="desk", ts=None, stale=False, signed=False):
        if v is None:
            return "–"
        evidence.append(
            dict(metric=k, value=v, source=src, as_of=ts or d["as_of"], stale=stale)
        )
        if not unit and isinstance(v, int) and not isinstance(v, bool):
            fmt = f"{v:+,d}" if signed else f"{v:,d}"
        else:
            fmt = f"{v:+,.2f}" if signed else f"{v:,.2f}"
        return f"{fmt}{unit}" + (" (stale)" if stale else "")

    def quote_text(k, key="value", signed=False):
        q = tape[k] or {}
        return fact(
            k,
            q.get(key),
            "%",
            q.get("source"),
            q.get("as_of"),
            q.get("stale", False),
            signed=signed,
        )

    price = quote_text("BTC", "change_pct", signed=True)
    flow = quote_text("STABLE_7D", signed=True)
    funding = quote_text("HL_BTC_FUNDING", signed=True)
    y = quote_text("TNX") if tape["TNX"] else fact("10Y", d["bond"]["yield_10y"], "%")
    mult = " · ".join(
        k + " " + fact(k + " DCA", a["multiplier"], "×") for k, a in d["dca"].items()
    )
    count = fact(
        "Farmer alerts",
        d["farmer"].get("attention_count"),
        src="farmer",
        ts=d["farmer"].get("journal_at"),
    )
    pulse = " / ".join(
        k + " " + fact(k + " LPs", n, ts=d["lp"]["pulse_at"])
        for k, n in d["lp"]["pulse"].items()
    )
    p = (tape["BTC"] or {}).get("change_pct")
    f = (tape["STABLE_7D"] or {}).get("value")
    apr = (tape["HL_BTC_FUNDING"] or {}).get("value")
    if p is None or f is None:
        headline = "Syncing live BTC price and stablecoin flows"
    elif p * f < 0:
        headline = f"BTC {price} (24h) diverges from {flow} stablecoin flow (7d)"
    elif f >= 0:
        headline = f"BTC {price} (24h) backed by {flow} stablecoin inflow (7d)"
    else:
        headline = f"BTC {price} (24h) tracks {flow} stablecoin outflow (7d)"
    return dict(
        headline=headline,
        bullets=[
            f"US 10Y {y} · {d['bond']['regime'] or 'Bond regime pending'} · Stables 7d {flow}",
            f"BTC funding {funding} APR · LP {d['lp']['mode'] or 'pending'}"
            + (" · " + pulse if pulse else ""),
            f"DCA {mult} · {d['venue_status'] or 'Venue check pending'} · Farmer alerts {count}",
        ],
        regime=dict(
            bull=f"Stablecoin inflow {flow} (7d)" if f is not None and f > 0 else None,
            base=f"BTC 24h {price}" if p is not None else None,
            bear=f"Stablecoin outflow {flow} (7d)"
            if f is not None and f < 0
            else f"Long carry {funding} APR"
            if apr is not None and apr > 0
            else None,
        ),
        evidence=evidence,
        synthesis=None,
    )


def synthesize(evidence):
    if os.getenv("RADAR_AI_SYNTH") != "1" or not evidence:
        return None
    with suppress(Exception):
        data = json.dumps(
            dict(
                model="llama3.2",
                stream=False,
                prompt="One short market observation using only these facts. No advice. "
                + json.dumps(evidence),
                options=dict(num_predict=70),
            )
        ).encode()
        req = Request(
            "http://127.0.0.1:11434/api/generate",
            data,
            {"Content-Type": "application/json"},
        )
        with build_opener(ProxyHandler({}), NoRedirect()).open(
            req, timeout=8
        ) as response:
            line = json.loads(response.read(16384))["response"][:400]
            if set(re.findall(r"-?\d+(?:\.\d+)?", line)) <= {
                str(i["value"]) for i in evidence
            }:
                return line


def share_up(coins, field):
    """Berapa persen koin yang naik. None kalau datanya terlalu sedikit buat disimpulkan."""
    known = [v for c in coins if (v := c.get(field)) is not None]
    return round(sum(v > 0 for v in known) / len(known) * 100, 1) if len(known) >= 50 else None


def snapshot(rows, desk, now):
    sources = {}
    data = {}
    for k, (ttl, _) in SOURCES.items():
        row = rows.get(k, {})
        ts = row.get("fetched_at")
        age = max(0, now - ts) if ts is not None else None
        status = "unavailable"
        if row.get("payload") is not None:
            data[k] = row["payload"]
            status = "live" if row.get("ok") and age < ttl else "stale"
        sources[k] = dict(
            status=status,
            ok=bool(row.get("ok")),
            fetched_at=ts,
            age_s=age,
            ttl_s=ttl,
            attempted_at=row.get("attempted_at"),
            error=row.get("error"),
            retry_after=row.get("retry_after"),
        )
    health = dict(
        total=len(sources),
        sources=sources,
        **{
            s: sum(r["status"] == s for r in sources.values())
            for s in ("live", "stale", "unavailable")
        },
    )

    def q(k, v, change=None, ts=None):
        if v is not None:
            return dict(
                value=v,
                change_pct=change,
                as_of=ts or sources[k]["fetched_at"],
                source=k,
                stale=sources[k]["status"] != "live",
            )

    macro = {
        s.upper(): q(k, r["value"], r["change_pct"], r["as_of"])
        for s in YAHOO
        if (r := data.get(k := "yahoo_" + s))
    }
    if macro.get("IHSG") and desk["ihsg"]["IHSG"]["price"] is None:
        desk["ihsg"]["IHSG"].update(
            price=macro["IHSG"]["value"],
            change_pct=macro["IHSG"]["change_pct"],
            stale=macro["IHSG"]["stale"],
        )
    if macro.get("TYX"):
        desk["bond"]["yield_30y"] = macro["TYX"]["value"]
    # The page never draws per-coin sparklines, and they are most of the payload.
    coins = [
        {f: v for f, v in c.items() if f != "sparkline"}
        for c in data.get("cg_markets", [])
    ]
    breadth = dict(
        coins=len(coins),
        up_24h_pct=share_up(coins, "change_24h_pct"),
        up_7d_pct=share_up(coins, "change_7d_pct"),
    )
    rebound = sorted(
        (
            c
            for c in coins[:100]
            if (c.get("from_ath_pct") or 0) <= -70 and (c.get("change_7d_pct") or 0) > 0
        ),
        key=lambda c: -c["change_7d_pct"],
    )[:8]
    coins = coins[:100]
    # Cache dari versi lama masih berupa daftar. Dilewat sampai penarikan berikutnya.
    fees, dexs = (
        p if isinstance(p := data.get(k), dict) else {} for k in ("llama_fees", "llama_dexs")
    )
    hacks = data.get("llama_hacks", [])
    recent = [h for h in hacks if h["ts"] >= now - 30 * DAY]
    tape = {
        s: next(
            (
                q("cg_markets", c["price"], c["change_24h_pct"])
                for c in coins
                if c["symbol"] == s
            ),
            None,
        )
        for s in ("BTC", "HYPE", "SOL")
    }
    tape.update({s: macro.get(s) for s in ("TNX", "DXY", "VIX", "IHSG", "USDIDR")})
    fng = data.get("fng", [])
    stable = data.get("llama_stable_chart", [])
    flow = delta(stable, 7, True) if stable else None
    perps = data.get("hl_perps", [])
    dv = {s: data.get("dvol_" + s.lower()) for s in ("BTC", "ETH")}
    tape.update(
        DVOL=q(
            "dvol_btc",
            (dv["BTC"] or {}).get("value"),
            ts=(dv["BTC"] or {}).get("as_of"),
        ),
        FNG=q("fng", fng[-1]["value"], ts=fng[-1]["ts"]) if fng else None,
        STABLE_7D=q("llama_stable_chart", flow),
        HL_BTC_FUNDING=next(
            (
                q("hl_perps", p["funding_apr_pct"])
                for p in perps
                if p["symbol"] == "BTC"
            ),
            None,
        ),
    )
    news = headlines(
        [
            dict(r, stale=sources[k]["status"] != "live")
            for k, v in sorted(data.items())
            if k.startswith("rss_")
            for r in v
        ],
        now,
    )
    return dict(
        version=1,
        status="live"
        if health["live"] == len(sources)
        else "partial"
        if data
        else "unavailable"
        if len(rows) == len(sources)
        else "warming_up",
        generated_at=now if rows else None,
        health=health,
        tape=tape,
        macro=macro,
        charts={
            s.upper(): r["history"]
            for s in YAHOO
            if (r := data.get("yahoo_" + s)) and r.get("history")
        },
        desk=desk,
        news=news,
        brief=morning(tape, desk),
        market={
            "global": data.get("cg_global", {}),
            "coins": coins,
            "btc_90d": data.get("cg_btc90", []),
            "fear_greed": fng,
            "breadth": breadth,
            "sectors": data.get("cg_sectors", []),
            "rebound": rebound,
            "movers": sorted(coins, key=lambda c: -abs(c["change_24h_pct"] or 0))[:10],
        },
        flows=dict(
            fees=fees.get("rows", []),
            fees_7d=fees.get("total_7d"),
            fees_7d_pct=fees.get("change_7d_pct"),
            dexs=dexs.get("rows", []),
            dex_7d=dexs.get("total_7d"),
            dex_7d_pct=dexs.get("change_7d_pct"),
            stablecoins=data.get("llama_stables", []),
            stable_180d=stable,
            stable_7d_pct=flow,
            tvl_movers=data.get("llama_protocols", []),
            stable_30d_pct=delta(stable, 30, True) if stable else None,
            yields=data.get("llama_yields", []),
            hacks=hacks,
            hacks_30d=dict(count=len(recent), usd=sum(h["amount_usd"] or 0 for h in recent)),
        ),
        derivatives=dict(perps=perps, dvol=dv),
        predictions=data.get(
            "poly_crypto", dict(ladders=dict(BTC=[], ETH=[], SOL=[]), events=[])
        ),
    )


def hub(s, result, now):
    """Analysis layer. A malformed desk section degrades to feeds only, never a 500."""
    result["news"] = tag_news(result["news"])
    for payload in (s, {}):
        with suppress(Exception):
            view = build_hub(payload, result, now)
            json.dumps(view, allow_nan=False)
            return view


def failure(exc, prev, now):
    failures = prev.get("failures", 0) + 1
    retry = now + min(3600, 60 * 2 ** min(6, failures - 1))
    code = "network_error"
    if isinstance(exc, HTTPError):
        code = "rate_limited" if exc.code == 429 else f"http_{exc.code}"
        after = (exc.headers or {}).get("Retry-After", "")
        retry = max(
            retry,
            now + int(after[:9])
            if after[:9].isascii() and after[:9].isdigit()
            else timestamp(after) or 0,
        )
    elif isinstance(exc, TimeoutError):
        code = "timeout"
    elif isinstance(exc, ET.ParseError):
        code = "invalid_xml"
    elif isinstance(exc, (ValueError, KeyError, IndexError, TypeError)):
        code = "invalid_payload"
    return dict(
        prev,
        attempted_at=now,
        ok=False,
        error=code,
        failures=failures,
        retry_after=retry,
    )


def save(db, k, row):
    with db:
        db.execute(
            """INSERT INTO radar_cache(source,payload,fetched_at,attempted_at,ok,error,failures,retry_after)
        VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(source) DO UPDATE SET
        payload=COALESCE(excluded.payload,payload), fetched_at=COALESCE(excluded.fetched_at,fetched_at),
        attempted_at=excluded.attempted_at,ok=excluded.ok,error=excluded.error,failures=excluded.failures,retry_after=excluded.retry_after""",
            (
                k,
                json.dumps(row["payload"], allow_nan=False) if row["ok"] else None,
                row.get("fetched_at"),
                row["attempted_at"],
                row["ok"],
                row["error"],
                row["failures"],
                row["retry_after"],
            ),
        )


class WireState:
    """Single writer. HTTP readers only access immutable published snapshots."""

    def __init__(self, state):
        self.state = state
        self.rows = {}
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.busy = False
        self.due = 0
        self.last_manual = -100
        now = int(time.time())
        self.result = snapshot({}, desk_data({}, {}, {}), now)
        self.result["hub"] = hub({}, self.result, now)
        self.ai_key = None
        self.ai = None
        self.farmer = {}
        self.desk_snapshot = {}

    def nudge(self):
        """Republish on the next poll instead of waiting out the 15s gap."""
        with self.lock:
            self.due = 0

    def schedule(self, force=False):
        with self.lock:
            now = time.monotonic()
            if (
                self.stop.is_set()
                or self.busy
                or (now < self.last_manual + 15 if force else now < self.due)
            ):
                return False
            self.busy = True
            if force:
                self.last_manual = now
            threading.Thread(target=self.run, args=(force,), daemon=True).start()
            return True

    def get(self):
        self.schedule()
        return dict(self.result, refreshing=self.busy)

    def publish(self):
        with self.state._lock:
            # Saving a catalyst or a setting drops the warm snapshot. Keep showing the
            # last one until the rebuild at the end of run() lands.
            s = self.state._snapshot or self.desk_snapshot
            pulse = self.state._pulse_cache.get(24) or {}
        try:
            desk = desk_data(s, pulse, self.farmer)
            json.dumps(desk, allow_nan=False)
        except Exception:
            s, desk = {}, desk_data({}, {}, self.farmer)
        self.desk_snapshot = s
        now = int(time.time())
        result = snapshot(self.rows, desk, now)
        result["hub"] = hub(s, result, now)
        dca = self.state.cfg.get("dca", {})
        result["hub"]["base_idr"] = {
            "BTC": dca.get("btc_base_idr"),
            "HYPE": dca.get("hype_base_idr"),
        }
        if result["brief"]["evidence"] == self.ai_key:
            result["brief"]["synthesis"] = self.ai
        self.result = result

    def run(self, force):
        db = None
        try:
            self.farmer = read_1bin_farmer()
            with suppress(sqlite3.Error, OSError):
                db = sqlite3.connect(
                    self.state.db_path.with_name("radar.db"), timeout=0.25
                )
                db.row_factory = sqlite3.Row
                db.execute("PRAGMA journal_mode=WAL")
                db.execute(SCHEMA)
                if not self.rows:
                    for r in db.execute(
                        "SELECT * FROM radar_cache WHERE schema_version=1"
                    ):
                        if r["source"] in SOURCES:
                            with suppress(Exception):
                                cached = dict(
                                    r,
                                    payload=json.loads(r["payload"])
                                    if r["payload"]
                                    else None,
                                )
                                # Reject an incompatible cache entry independently.
                                probe = snapshot(
                                    {r["source"]: cached},
                                    desk_data({}, {}, {}),
                                    int(time.time()),
                                )
                                json.dumps(probe, allow_nan=False)
                                self.rows[r["source"]] = cached
            self.publish()

            def due(k):
                row = self.rows.get(k, {})
                return (row.get("retry_after") or 0) <= time.time() and (
                    force
                    or not row.get("ok")
                    or time.time() >= row["fetched_at"] + SOURCES[k][0]
                )

            with ThreadPoolExecutor(6, thread_name_prefix="wire") as pool:
                jobs = {pool.submit(fetch, k): k for k in SOURCES if due(k)}
                for job in as_completed(jobs):
                    if self.stop.is_set():
                        for pending in jobs:
                            pending.cancel()
                        return
                    k = jobs[job]
                    now = int(time.time())
                    prev = self.rows.get(k, {})
                    try:
                        self.rows[k] = dict(
                            payload=job.result(),
                            fetched_at=now,
                            attempted_at=now,
                            ok=True,
                            error=None,
                            failures=0,
                            retry_after=None,
                        )
                        self.publish()
                    except Exception as exc:
                        self.rows[k] = failure(exc, prev, now)
                        self.publish()
                    if db is not None:
                        with suppress(sqlite3.Error):
                            save(db, k, self.rows[k])
            if self.state._thread and not self.state.has_warm_snapshot():
                self.state.get_snapshot()
                self.publish()
            evidence = self.result["brief"]["evidence"]
            if evidence != self.ai_key:
                self.ai = synthesize(evidence)
                self.ai_key = evidence
                self.publish()
        except Exception:
            self.result = dict(
                self.result, status="partial" if self.rows else "unavailable"
            )
        finally:
            if db is not None:
                db.close()
            with self.lock:
                self.busy = False
                self.due = time.monotonic() + 15
