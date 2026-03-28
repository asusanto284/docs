"""
Scrapes integration.wpay.com.au for documentation relevant to a search query.

Three-tier strategy (tried in order):
  1. Site search API endpoint (common in Mintlify/Readme.io hosted docs)
  2. Sitemap crawl + keyword matching
  3. Root crawl with link scoring

Uses browser-like headers + a requests.Session for cookie persistence to avoid 403s.
"""

import re
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

_BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-AU,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}

_MAX_CONTENT_CHARS = 8_000


@dataclass
class ScrapedPage:
    url: str
    title: str
    content: str


@dataclass
class ScrapeResult:
    pages: list[ScrapedPage]
    source_urls: list[str]
    strategy_used: str
    is_best_effort: bool  # True when results may be incomplete


class Scraper:
    def __init__(self, base_url: str, timeout: int = 15, max_pages: int = 5):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_pages = max_pages
        self._session = requests.Session()
        self._session.headers.update(_BROWSER_HEADERS)
        self._warmed_up = False

    def search(self, query: str) -> ScrapeResult:
        self._warmup()
        terms = _extract_terms(query)

        # Tier 1: site search API
        pages, strategy = self._try_search_api(query)
        if pages:
            return ScrapeResult(
                pages=pages,
                source_urls=[p.url for p in pages],
                strategy_used=strategy,
                is_best_effort=False,
            )

        # Tier 2: sitemap
        pages = self._try_sitemap(terms)
        if pages:
            return ScrapeResult(
                pages=pages,
                source_urls=[p.url for p in pages],
                strategy_used="sitemap",
                is_best_effort=False,
            )

        # Tier 3: root crawl
        pages = self._try_crawl(terms)
        is_best_effort = len(pages) == 0
        return ScrapeResult(
            pages=pages,
            source_urls=[p.url for p in pages],
            strategy_used="crawl",
            is_best_effort=is_best_effort,
        )

    # ------------------------------------------------------------------
    # Tier 1 — search API
    # ------------------------------------------------------------------

    def _try_search_api(self, query: str) -> tuple[list[ScrapedPage], str]:
        candidates = [
            (f"{self.base_url}/api/search", {"query": query}),
            (f"{self.base_url}/api/search", {"q": query}),
            (f"{self.base_url}/search", {"q": query}),
        ]
        for url, params in candidates:
            try:
                resp = self._get(url, params=params, accept_json=True)
                if resp is None or resp.status_code != 200:
                    continue
                ct = resp.headers.get("content-type", "")
                if "json" not in ct:
                    continue
                data = resp.json()
                result_urls = _extract_urls_from_search_json(data, self.base_url)
                if result_urls:
                    pages = self._fetch_pages(result_urls[: self.max_pages])
                    if pages:
                        return pages, "search_api"
            except Exception:
                continue
        return [], ""

    # ------------------------------------------------------------------
    # Tier 2 — sitemap
    # ------------------------------------------------------------------

    def _try_sitemap(self, terms: list[str]) -> list[ScrapedPage]:
        for sitemap_url in [
            f"{self.base_url}/sitemap.xml",
            f"{self.base_url}/sitemap_index.xml",
        ]:
            try:
                resp = self._get(sitemap_url)
                if resp is None or resp.status_code != 200:
                    continue
                soup = BeautifulSoup(resp.text, "lxml-xml")
                locs = [tag.text.strip() for tag in soup.find_all("loc")]
                if not locs:
                    continue
                scored = _score_urls(locs, terms)
                top_urls = [u for u, _ in scored[: self.max_pages]]
                pages = self._fetch_pages(top_urls)
                if pages:
                    return pages
            except Exception:
                continue
        return []

    # ------------------------------------------------------------------
    # Tier 3 — crawl from root
    # ------------------------------------------------------------------

    def _try_crawl(self, terms: list[str]) -> list[ScrapedPage]:
        try:
            resp = self._get(self.base_url)
            if resp is None or resp.status_code != 200:
                return []
            soup = BeautifulSoup(resp.text, "lxml")
            links = []
            for a in soup.find_all("a", href=True):
                href = a["href"]
                full = urljoin(self.base_url, href)
                if urlparse(full).netloc == urlparse(self.base_url).netloc:
                    anchor_text = a.get_text(strip=True)
                    links.append((full, anchor_text))

            # Score by how many terms appear in URL path + anchor text
            def score(item: tuple[str, str]) -> int:
                url, anchor = item
                combined = (urlparse(url).path + " " + anchor).lower()
                return sum(1 for t in terms if t in combined)

            links.sort(key=score, reverse=True)
            top_urls = list({u for u, _ in links[: self.max_pages * 2]})
            pages = self._fetch_pages(top_urls[: self.max_pages])
            return pages
        except Exception:
            return []

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _warmup(self):
        if self._warmed_up:
            return
        try:
            self._get(self.base_url)
        except Exception:
            pass
        self._warmed_up = True

    def _get(self, url: str, params: dict | None = None, accept_json: bool = False):
        headers = {}
        if accept_json:
            headers["Accept"] = "application/json"
        return self._session.get(
            url, params=params, headers=headers, timeout=self.timeout, allow_redirects=True
        )

    def _fetch_pages(self, urls: list[str]) -> list[ScrapedPage]:
        pages = []
        for url in urls:
            try:
                resp = self._get(url)
                if resp is None or resp.status_code != 200:
                    continue
                page = _extract_page_content(resp.text, url)
                if page.content.strip():
                    pages.append(page)
            except Exception:
                continue
        return pages


# ------------------------------------------------------------------
# Utilities
# ------------------------------------------------------------------

def _extract_terms(query: str) -> list[str]:
    stopwords = {"a", "an", "the", "is", "in", "on", "at", "to", "how", "do", "i", "for", "what"}
    words = re.findall(r"[a-z0-9]+", query.lower())
    return [w for w in words if w not in stopwords and len(w) > 2]


def _score_urls(urls: list[str], terms: list[str]) -> list[tuple[str, int]]:
    scored = []
    for url in urls:
        path = urlparse(url).path.lower()
        score = sum(1 for t in terms if t in path)
        scored.append((url, score))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored


def _extract_urls_from_search_json(data, base_url: str) -> list[str]:
    urls = []
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        for key in ("results", "hits", "data", "items", "pages"):
            if key in data and isinstance(data[key], list):
                items = data[key]
                break
        else:
            items = []
    else:
        return []

    for item in items:
        if not isinstance(item, dict):
            continue
        for key in ("url", "path", "slug", "href", "link"):
            val = item.get(key, "")
            if val:
                full = val if val.startswith("http") else urljoin(base_url, val)
                urls.append(full)
                break
    return urls


def _extract_page_content(html: str, url: str) -> ScrapedPage:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["nav", "footer", "script", "style", "header"]):
        tag.decompose()
    content_el = (
        soup.find("main")
        or soup.find("article")
        or soup.find(attrs={"role": "main"})
        or soup.body
    )
    text = content_el.get_text(separator="\n", strip=True) if content_el else ""
    title = soup.title.string.strip() if soup.title and soup.title.string else url
    return ScrapedPage(url=url, title=title, content=text[:_MAX_CONTENT_CHARS])
