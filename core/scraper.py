"""
웹 스크래퍼 모듈
설정된 사이트에서 뉴스/정보를 수집합니다.
"""

import logging
from dataclasses import dataclass
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}
REQUEST_TIMEOUT = 15


@dataclass
class Article:
    title: str
    link: str
    source: str
    summary: str = ""


def _fetch_page(url: str, name: str, parser: str = "lxml") -> BeautifulSoup | None:
    """URL에서 페이지를 가져와 파싱합니다."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
    except requests.RequestException as e:
        logger.error("[%s] 페이지 요청 실패: %s", name, e)
        return None
    return BeautifulSoup(resp.text, parser)


def _matches_keywords(text: str, keywords: list[str]) -> bool:
    """키워드 필터링: 빈 리스트면 전체 통과."""
    if not keywords:
        return True
    text_lower = text.lower()
    return any(kw.lower() in text_lower for kw in keywords)


def scrape_css(site_config: dict) -> list[Article]:
    """CSS 셀렉터 기반으로 사이트를 스크래핑합니다."""
    url = site_config["url"]
    name = site_config["name"]
    max_items = site_config.get("max_items", 10)
    keywords = site_config.get("keywords", [])

    soup = _fetch_page(url, name)
    if not soup:
        return []

    articles: list[Article] = []
    for item in soup.select(site_config["selector"])[:max_items * 2]:
        title_el = item.select_one(site_config["title_selector"])
        if not title_el:
            continue

        title = title_el.get_text(strip=True)
        if not _matches_keywords(title, keywords):
            continue

        link = ""
        link_el = item.select_one(site_config["link_selector"])
        if link_el:
            href = link_el.get("href", "")
            link = href if href.startswith("http") else urljoin(url, href)

        articles.append(Article(title=title, link=link, source=name))
        if len(articles) >= max_items:
            break

    logger.info("[%s] %d개 항목 수집 완료", name, len(articles))
    return articles


def scrape_rss(site_config: dict) -> list[Article]:
    """RSS 피드에서 기사를 수집합니다."""
    url = site_config["url"]
    name = site_config["name"]
    max_items = site_config.get("max_items", 10)
    keywords = site_config.get("keywords", [])

    soup = _fetch_page(url, name, parser="lxml-xml")
    if not soup:
        return []

    articles: list[Article] = []
    for item in soup.find_all("item"):
        title_tag = item.find("title")
        if not title_tag:
            continue

        title = title_tag.get_text(strip=True)
        if not _matches_keywords(title, keywords):
            continue

        link_tag = item.find("link")
        link = link_tag.get_text(strip=True) if link_tag else ""

        articles.append(Article(title=title, link=link, source=name))
        if len(articles) >= max_items:
            break

    logger.info("[%s] %d개 항목 수집 완료 (RSS)", name, len(articles))
    return articles


SCRAPERS = {
    "css": scrape_css,
    "rss": scrape_rss,
}


def scrape_all(sites: list[dict]) -> dict[str, list[Article]]:
    """모든 사이트에서 정보를 수집합니다."""
    results: dict[str, list[Article]] = {}

    for site in sites:
        name = site.get("name", "알 수 없음")
        scrape_type = site.get("type", "css")
        scraper_fn = SCRAPERS.get(scrape_type)

        if not scraper_fn:
            logger.error("[%s] 지원하지 않는 수집 방식: %s", name, scrape_type)
            continue

        logger.info("[%s] 수집 시작...", name)
        try:
            articles = scraper_fn(site)
            if articles:
                results[name] = articles
        except Exception as e:
            logger.error("[%s] 수집 중 오류 발생: %s", name, e)

    return results
