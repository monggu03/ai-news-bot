"""
중복 제거 모듈
전송 이력을 관리하여 같은 기사를 다시 보내지 않습니다.
"""

import hashlib
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path

from .scraper import Article

logger = logging.getLogger(__name__)


def _compute_key(title: str, link: str) -> str:
    """제목+링크 조합으로 고유 해시 키를 생성합니다."""
    raw = f"{title.strip().lower()}|{link.strip()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _load_history(path: Path) -> list[dict]:
    """전송 이력 JSON 파일을 로드합니다."""
    if not path.exists():
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("articles", [])
    except (json.JSONDecodeError, KeyError):
        logger.warning("전송 이력 파일이 손상되었습니다. 초기화합니다.")
        return []


def filter_duplicates(results: dict[str, list[Article]], history_path: Path) -> dict[str, list[Article]]:
    """이미 전송한 기사를 제거합니다."""
    history_keys = {a.get("key", "") for a in _load_history(history_path)}
    filtered: dict[str, list[Article]] = {}

    total_before = sum(len(arts) for arts in results.values())
    removed = 0

    for source_name, articles in results.items():
        new_articles = []
        for article in articles:
            if _compute_key(article.title, article.link) in history_keys:
                removed += 1
                continue
            new_articles.append(article)

        if new_articles:
            filtered[source_name] = new_articles

    logger.info("중복 제거: %d개 중 %d개 제거 → %d개 전송 예정",
                total_before, removed, total_before - removed)
    return filtered


def save_history(results: dict[str, list[Article]], history_path: Path, max_days: int = 30) -> None:
    """전송한 기사를 이력에 추가하고, 오래된 기록을 정리합니다."""
    now = datetime.now()
    cutoff = (now - timedelta(days=max_days)).isoformat()
    now_str = now.isoformat()

    existing = [a for a in _load_history(history_path) if a.get("sent_at", "") >= cutoff]

    for source_name, articles in results.items():
        for article in articles:
            existing.append({
                "key": _compute_key(article.title, article.link),
                "title": article.title,
                "link": article.link,
                "source": source_name,
                "summary": article.summary,
                "sent_at": now_str,
            })

    with open(history_path, "w", encoding="utf-8") as f:
        json.dump({"articles": existing}, f, ensure_ascii=False, indent=2)

    new_count = sum(len(arts) for arts in results.values())
    logger.info("전송 이력 저장: %d개 추가 (총 %d개 보관 중)", new_count, len(existing))
