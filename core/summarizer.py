"""
AI 요약 모듈
Groq API (무료)를 사용하여 기사를 요약합니다.
"""

import logging
import time

import requests
from bs4 import BeautifulSoup

from .scraper import Article, HEADERS, REQUEST_TIMEOUT

logger = logging.getLogger(__name__)

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

SYSTEM_PROMPT = (
    "당신은 뉴스 기사를 간결하게 요약하는 한국어 AI 비서입니다. "
    "2-3문장으로 핵심 내용만 요약하세요. "
    "영어 기사도 한국어로 요약하세요."
)


def _fetch_article_text(url: str) -> str:
    """기사 URL에서 본문 텍스트를 추출합니다."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
    except requests.RequestException as e:
        logger.warning("기사 페이지 접근 실패: %s", e)
        return ""

    soup = BeautifulSoup(resp.text, "lxml")

    for tag in soup.find_all(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()

    content = soup.find("article") or soup.find("main") or soup.find("body")
    if not content:
        return ""

    text = content.get_text(separator="\n", strip=True)
    return text[:3000]


def call_groq(api_key: str, model: str, max_tokens: int,
              system_prompt: str, user_msg: str) -> str:
    """Groq API를 호출하여 응답을 반환합니다."""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_msg},
        ],
    }

    resp = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def summarize_article(title: str, link: str, api_key: str,
                      model: str, max_tokens: int) -> str:
    """단일 기사를 Groq API로 요약합니다."""
    body = _fetch_article_text(link) if link else ""

    if body:
        user_msg = f"다음 기사를 요약해주세요.\n\n제목: {title}\n\n본문:\n{body}"
    else:
        user_msg = f"다음 기사 제목을 바탕으로 간단히 설명해주세요.\n\n제목: {title}"

    try:
        return call_groq(api_key, model, max_tokens, SYSTEM_PROMPT, user_msg)
    except Exception as e:
        logger.error("Groq API 요약 실패 [%s]: %s", title[:30], e)
        return ""


def summarize_articles(results: dict[str, list[Article]], config: dict) -> dict[str, list[Article]]:
    """모든 기사에 AI 요약을 추가합니다."""
    api_key = config.get("api_key", "")
    model = config.get("model", "llama-3.3-70b-versatile")
    max_tokens = config.get("max_tokens", 200)
    delay = config.get("delay_between_calls", 0.5)

    if not api_key or "여기에" in api_key:
        logger.error("Groq API 키가 설정되지 않았습니다.")
        return results

    total = sum(len(arts) for arts in results.values())
    done = 0

    for source_name, articles in results.items():
        for article in articles:
            done += 1
            logger.info("요약 중 (%d/%d): %s", done, total, article.title[:40])
            article.summary = summarize_article(article.title, article.link, api_key, model, max_tokens)
            if delay > 0 and done < total:
                time.sleep(delay)

    summarized = sum(1 for arts in results.values() for a in arts if a.summary)
    logger.info("요약 완료: %d/%d개 기사 요약 성공", summarized, total)
    return results
