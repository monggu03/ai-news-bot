"""
디스코드 알림 모듈
수집 결과를 디스코드 웹훅으로 전송합니다.
"""

import logging
from datetime import datetime, timezone

import requests

from .scraper import Article

logger = logging.getLogger(__name__)

MAX_EMBED_DESCRIPTION = 4000
MAX_EMBEDS_PER_MESSAGE = 10
DISCORD_TIMEOUT = 10

# 카테고리별 색상
COLORS = [
    0x5865F2,  # 블루퍼플
    0x57F287,  # 그린
    0xFEE75C,  # 옐로우
    0xEB459E,  # 핑크
    0xED4245,  # 레드
    0xF47B67,  # 오렌지
    0x3BA55D,  # 다크그린
]


def _build_embeds(results: dict[str, list[Article]]) -> list[dict]:
    """수집 결과를 디스코드 embed 형식으로 변환합니다."""
    embeds = []

    for idx, (source_name, articles) in enumerate(results.items()):
        lines = []
        for i, article in enumerate(articles, 1):
            if article.link:
                line = f"**{i}.** [{article.title}]({article.link})"
            else:
                line = f"**{i}.** {article.title}"
            if article.summary:
                line += f"\n> {article.summary}"
            lines.append(line)

        description = "\n".join(lines)
        if len(description) > MAX_EMBED_DESCRIPTION:
            description = description[:MAX_EMBED_DESCRIPTION - 3] + "..."

        embed = {
            "title": f"📰 {source_name}",
            "description": description,
            "color": COLORS[idx % len(COLORS)],
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        embeds.append(embed)

    return embeds


def send_discord(webhook_url: str, results: dict[str, list[Article]],
                 username: str = "AI 비서", avatar_url: str = "") -> bool:
    """디스코드 웹훅으로 수집 결과를 전송합니다."""
    if not results:
        logger.info("수집 결과가 없어 알림을 보내지 않습니다.")
        return True

    embeds = _build_embeds(results)

    total_articles = sum(len(arts) for arts in results.values())
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    payload = {
        "username": username,
        "content": f"🤖 **AI 비서 리포트** — {now}\n총 **{total_articles}개** 항목을 수집했습니다.",
        "embeds": embeds[:MAX_EMBEDS_PER_MESSAGE],
    }
    if avatar_url:
        payload["avatar_url"] = avatar_url

    try:
        resp = requests.post(webhook_url, json=payload, timeout=DISCORD_TIMEOUT)
        if resp.status_code == 204:
            logger.info("디스코드 알림 전송 성공!")
            return True
        else:
            logger.error("디스코드 전송 실패 (HTTP %d): %s", resp.status_code, resp.text)
            return False
    except requests.RequestException as e:
        logger.error("디스코드 전송 중 오류: %s", e)
        return False


def send_error_notification(webhook_url: str, error_msg: str,
                            username: str = "AI 비서") -> None:
    """오류 발생 시 디스코드로 오류 알림을 보냅니다."""
    payload = {
        "username": username,
        "embeds": [{
            "title": "⚠️ AI 비서 오류 발생",
            "description": f"```\n{error_msg}\n```",
            "color": 0xED4245,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }],
    }

    try:
        requests.post(webhook_url, json=payload, timeout=DISCORD_TIMEOUT)
    except requests.RequestException:
        logger.error("오류 알림 전송에도 실패했습니다.")
