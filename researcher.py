import re
import urllib.parse
from dataclasses import dataclass, field

import feedparser
import httpx
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}
TIMEOUT = 10
SHORT_TIMEOUT = 6

# Extra paths to try beyond the homepage
# Works for static/SSR sites; SPAs will return empty JS shell (handled gracefully)
EXTRA_PATHS = ["/about", "/about-us", "/mission", "/company", "/protocol", "/faq", "/blog"]


@dataclass
class ProtocolResearch:
    name: str
    website_text: str = ""       # homepage content
    extra_pages: str = ""        # /about, /mission etc.
    news: list[str] = field(default_factory=list)
    tvl: str = "N/A"
    tvl_trend: str = ""          # e.g. "+23.4% (30d)" or "-8.1% (30d)"
    coingecko_desc: str = ""
    twitter_bio: str = ""
    user_context: str = ""       # manually provided by the user


def fetch_website(url: str) -> str:
    if not url:
        return ""
    try:
        resp = httpx.get(url, headers=HEADERS, timeout=TIMEOUT, follow_redirects=True)
        soup = BeautifulSoup(resp.text, "html.parser")
        parts = []
        title = soup.find("title")
        if title:
            parts.append(f"Title: {title.get_text(strip=True)}")
        meta_desc = soup.find("meta", attrs={"name": "description"})
        if meta_desc and meta_desc.get("content"):
            parts.append(f"Description: {meta_desc['content']}")
        for tag in soup.find_all(["h1", "h2"]):
            text = tag.get_text(strip=True)
            if text:
                parts.append(f"Heading: {text}")
        body_text = ""
        for p in soup.find_all("p"):
            text = p.get_text(strip=True)
            if text:
                body_text += text + " "
            if len(body_text) >= 800:
                break
        if body_text:
            parts.append(f"Body: {body_text[:800]}")
        return "\n".join(parts)
    except Exception:
        return ""


def fetch_extra_pages(base_url: str) -> str:
    """Try /about, /about-us, /mission and extract useful text from whichever loads."""
    if not base_url:
        return ""
    base = base_url.rstrip("/")
    results = []
    for path in EXTRA_PATHS:
        try:
            resp = httpx.get(
                base + path, headers=HEADERS,
                timeout=SHORT_TIMEOUT, follow_redirects=True
            )
            if resp.status_code != 200:
                continue
            ct = resp.headers.get("content-type", "")
            if "text/html" not in ct:
                continue
            soup = BeautifulSoup(resp.text, "html.parser")
            parts = []
            for tag in soup.find_all(["h1", "h2", "h3"]):
                text = tag.get_text(strip=True)
                if text and len(text) > 3:
                    parts.append(text)
            char_count = 0
            for p in soup.find_all("p"):
                text = p.get_text(strip=True)
                if text and len(text) > 20:
                    parts.append(text)
                    char_count += len(text)
                    if char_count >= 600:
                        break
            if parts:
                results.append(f"[{path}]\n" + "\n".join(parts[:15]))
        except Exception:
            continue
    return "\n\n".join(results)


def fetch_news(name: str) -> list[str]:
    try:
        query = urllib.parse.quote(f"{name} crypto")
        url = f"https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en"
        feed = feedparser.parse(url)
        results = []
        for entry in feed.entries[:10]:
            title = getattr(entry, "title", "")
            summary = getattr(entry, "summary", "")
            summary = BeautifulSoup(summary, "html.parser").get_text(strip=True)
            summary = summary[:200] if summary else ""
            results.append(f"{title} — {summary}" if summary else title)
        return results
    except Exception:
        return []


def fetch_defi_metrics(name: str) -> tuple[str, str, str]:
    """Returns (tvl, tvl_trend, coingecko_desc)"""
    tvl = "N/A"
    tvl_trend = ""
    cg_desc = ""

    # DeFiLlama — current TVL + 30-day trend
    try:
        resp = httpx.get("https://api.llama.fi/protocols", timeout=TIMEOUT)
        protocols = resp.json()
        name_lower = name.lower()
        best = None
        for p in protocols:
            pname = p.get("name", "").lower()
            slug = p.get("slug", "").lower()
            if pname == name_lower or slug == name_lower:
                best = p
                break
            if name_lower in pname or name_lower in slug:
                if best is None:
                    best = p
        if best:
            raw_tvl = best.get("tvl", 0) or 0
            if raw_tvl > 0:
                if raw_tvl >= 1_000_000_000:
                    tvl = f"${raw_tvl / 1_000_000_000:.1f}B"
                elif raw_tvl >= 1_000_000:
                    tvl = f"${raw_tvl / 1_000_000:.0f}M"
                else:
                    tvl = f"${raw_tvl:,.0f}"

            # Fetch historical data for 30-day trend
            slug = best.get("slug", "")
            if slug:
                try:
                    hist = httpx.get(
                        f"https://api.llama.fi/protocol/{slug}", timeout=TIMEOUT
                    )
                    hist_data = hist.json()
                    tvl_series = hist_data.get("tvl", [])
                    if len(tvl_series) >= 30:
                        current_val = tvl_series[-1].get("totalLiquidityUSD", 0) or 0
                        past_val = tvl_series[-30].get("totalLiquidityUSD", 0) or 0
                        if past_val > 0 and current_val > 0:
                            pct = ((current_val - past_val) / past_val) * 100
                            sign = "+" if pct >= 0 else ""
                            tvl_trend = f"{sign}{pct:.1f}% (30d)"
                except Exception:
                    pass
    except Exception:
        pass

    # CoinGecko description
    try:
        query = urllib.parse.quote(name)
        search_resp = httpx.get(
            f"https://api.coingecko.com/api/v3/search?query={query}",
            timeout=TIMEOUT,
        )
        coins = search_resp.json().get("coins", [])
        if coins:
            coin_id = coins[0].get("id", "")
            if coin_id:
                detail_resp = httpx.get(
                    f"https://api.coingecko.com/api/v3/coins/{coin_id}",
                    params={
                        "localization": "false", "tickers": "false",
                        "market_data": "false", "community_data": "false",
                        "developer_data": "false",
                    },
                    timeout=TIMEOUT,
                )
                desc = detail_resp.json().get("description", {}).get("en", "") or ""
                desc = BeautifulSoup(desc, "html.parser").get_text(strip=True)
                cg_desc = desc[:300]
    except Exception:
        pass

    return tvl, tvl_trend, cg_desc


def fetch_twitter_bio(name: str) -> str:
    try:
        query = urllib.parse.quote(f"{name} crypto twitter")
        url = f"https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en"
        feed = feedparser.parse(url)
        if feed.entries:
            summary = getattr(feed.entries[0], "summary", "")
            if summary:
                return BeautifulSoup(summary, "html.parser").get_text(strip=True)[:300]
    except Exception:
        pass
    return ""


def research_protocol(name: str, website_url: str = "", user_context: str = "") -> ProtocolResearch:
    result = ProtocolResearch(name=name, user_context=user_context)

    print(f"  Researching {name}...")

    # Homepage
    result.website_text = fetch_website(website_url)
    website_status = "✓" if result.website_text else ("⚠ (skipped)" if not website_url else "⚠")
    print(f"    homepage {website_status}", end="  ", flush=True)

    # Extra pages (/about etc.)
    result.extra_pages = fetch_extra_pages(website_url)
    extra_count = result.extra_pages.count("[/")
    extra_status = f"extra pages ({extra_count}) ✓" if extra_count > 0 else "extra pages ⚠"
    print(extra_status, end="  ", flush=True)

    # News
    result.news = fetch_news(name)
    news_count = len(result.news)
    print(f"news ({news_count}) {'✓' if news_count else '⚠'}", end="  ", flush=True)

    # DeFiLlama + CoinGecko
    result.tvl, result.tvl_trend, result.coingecko_desc = fetch_defi_metrics(name)
    tvl_str = result.tvl
    if result.tvl_trend:
        tvl_str += f" {result.tvl_trend}"
    print(f"TVL: {tvl_str} {'✓' if result.tvl != 'N/A' else '⚠'}", end="  ", flush=True)

    # Twitter
    result.twitter_bio = fetch_twitter_bio(name)
    print(f"twitter {'✓' if result.twitter_bio else '⚠'}")

    return result
