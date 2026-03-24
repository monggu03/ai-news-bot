"""
주간 리포트 모듈
한 주간 수집한 기사를 분석하여 트렌드 요약을 생성합니다.
"""

import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from .summarizer import call_groq

logger = logging.getLogger(__name__)

REPORT_SYSTEM_PROMPT = (
    "당신은 IT/기술 뉴스 트렌드를 분석하는 한국어 AI 분석가입니다. "
    "주어진 기사 목록을 분석하여 다음 형식으로 주간 리포트를 작성하세요:\n\n"
    "1. 이번 주 핵심 트렌드 (3~5개, 각 1~2문장)\n"
    "2. 주목할 만한 기사 TOP 3 (제목과 이유)\n"
    "3. 다음 주 주목할 키워드 (3~5개)\n\n"
    "간결하고 핵심만 담아주세요. 영어 기사도 한국어로 분석하세요."
)

DISCORD_TIMEOUT = 10


def _load_week_articles(history_path: Path) -> list[dict]:
    """최근 7일간 수집한 기사를 불러옵니다."""
    if not history_path.exists():
        return []
    try:
        with open(history_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, KeyError):
        return []

    cutoff = (datetime.now() - timedelta(days=7)).isoformat()
    articles = data.get("articles", [])
    return [a for a in articles if a.get("sent_at", "") >= cutoff]


def generate_weekly_report(config: dict, history_path: Path) -> str | None:
    """주간 트렌드 리포트를 생성합니다."""
    articles = _load_week_articles(history_path)

    if not articles:
        logger.info("주간 리포트: 이번 주 수집한 기사가 없습니다.")
        return None

    # 기사 목록을 텍스트로 변환
    lines = []
    for a in articles:
        source = a.get("source", "")
        title = a.get("title", "")
        summary = a.get("summary", "")
        line = f"[{source}] {title}"
        if summary:
            line += f" — {summary}"
        lines.append(line)

    article_text = "\n".join(lines)
    user_msg = f"이번 주 수집한 기사 {len(articles)}개를 분석해주세요.\n\n{article_text}"

    summarizer_cfg = config.get("summarizer", {})
    api_key = summarizer_cfg.get("api_key", "")
    model = summarizer_cfg.get("model", "llama-3.3-70b-versatile")

    if not api_key or "여기에" in api_key:
        logger.error("주간 리포트: Groq API 키가 설정되지 않았습니다.")
        return None

    try:
        report = call_groq(api_key, model, 1000, REPORT_SYSTEM_PROMPT, user_msg)
        logger.info("주간 리포트 생성 완료 (%d개 기사 분석)", len(articles))
        return report
    except Exception as e:
        logger.error("주간 리포트 생성 실패: %s", e)
        return None


def send_weekly_report(webhook_url: str, report: str, username: str = "AI 비서") -> bool:
    """주간 리포트를 디스코드로 전송합니다."""
    now = datetime.now().strftime("%Y-%m-%d")

    payload = {
        "username": username,
        "embeds": [{
            "title": f"📊 주간 뉴스 리포트 — {now}",
            "description": report,
            "color": 0x5865F2,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }],
    }

    try:
        resp = requests.post(webhook_url, json=payload, timeout=DISCORD_TIMEOUT)
        if resp.status_code == 204:
            logger.info("주간 리포트 전송 성공!")
            return True
        else:
            logger.error("주간 리포트 전송 실패 (HTTP %d): %s", resp.status_code, resp.text)
            return False
    except requests.RequestException as e:
        logger.error("주간 리포트 전송 중 오류: %s", e)
        return False
