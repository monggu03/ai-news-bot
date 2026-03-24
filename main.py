"""
AI 비서 - 메인 실행 스크립트
매일 지정된 시간에 웹에서 정보를 수집하고 디스코드로 알림을 보냅니다.
"""

import argparse
import logging
import sys
from pathlib import Path

import yaml

from core import (
    scrape_all, send_discord, send_error_notification,
    summarize_articles, filter_duplicates, save_history,
    generate_weekly_report, send_weekly_report,
)

BASE_DIR = Path(__file__).parent


def load_config(config_path: Path) -> dict:
    if not config_path.exists():
        print(f"[오류] 설정 파일을 찾을 수 없습니다: {config_path}")
        sys.exit(1)
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def setup_logging(config: dict) -> None:
    log_cfg = config.get("logging", {})
    level = getattr(logging, log_cfg.get("level", "INFO").upper(), logging.INFO)
    log_file = BASE_DIR / log_cfg.get("file", "data/assistant.log")

    log_file.parent.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(open(sys.stdout.fileno(), mode='w', encoding='utf-8', closefd=False)),
        ],
    )


def run(config: dict) -> None:
    setup_logging(config)
    logger = logging.getLogger("main")
    logger.info("AI 비서 실행 시작")

    discord_cfg = config.get("discord", {})
    webhook_url = discord_cfg.get("webhook_url", "")

    if not webhook_url or "여기에" in webhook_url:
        logger.error("디스코드 웹훅 URL이 설정되지 않았습니다. config.yaml을 확인하세요.")
        sys.exit(1)

    sites = config.get("sites", [])
    if not sites:
        logger.warning("수집할 사이트가 설정되지 않았습니다.")
        return

    # 수집
    try:
        results = scrape_all(sites)
    except Exception as e:
        logger.error("수집 중 치명적 오류: %s", e)
        send_error_notification(webhook_url, str(e), discord_cfg.get("username", "AI 비서"))
        return

    # 중복 제거
    dedup_cfg = config.get("dedup", {})
    history_path = BASE_DIR / dedup_cfg.get("history_file", "data/sent_articles.json")
    if dedup_cfg.get("enabled", False):
        history_path.parent.mkdir(parents=True, exist_ok=True)
        results = filter_duplicates(results, history_path)

    if not results:
        logger.info("새로운 기사가 없습니다. 전송을 건너뜁니다.")
        return

    # AI 요약 (중복 제거 후 새 기사만 요약)
    summarizer_cfg = config.get("summarizer", {})
    if summarizer_cfg.get("enabled", False):
        logger.info("AI 요약 시작...")
        results = summarize_articles(results, summarizer_cfg)

    # 디스코드 전송
    username = discord_cfg.get("username", "AI 비서")
    avatar_url = discord_cfg.get("avatar_url", "")
    success = send_discord(webhook_url, results, username, avatar_url)

    if success:
        if dedup_cfg.get("enabled", False):
            save_history(results, history_path, dedup_cfg.get("max_days", 30))
        logger.info("모든 작업 완료!")
    else:
        logger.error("알림 전송에 실패했습니다.")

    # 주간 리포트 (금요일에 자동 실행)
    report_cfg = config.get("weekly_report", {})
    if report_cfg.get("enabled", False):
        from datetime import datetime
        today = datetime.now().strftime("%a").lower()
        report_day = report_cfg.get("day", "fri")
        if today == report_day:
            logger.info("주간 리포트 생성 시작...")
            report = generate_weekly_report(config, history_path)
            if report:
                send_weekly_report(webhook_url, report, username)


def main():
    parser = argparse.ArgumentParser(description="AI 비서 - 웹 정보 수집 및 디스코드 알림")
    parser.add_argument("--config", type=str, default="config.yaml", help="설정 파일 경로")
    parser.add_argument("--weekly-report", action="store_true", help="주간 리포트 즉시 생성")
    args = parser.parse_args()

    config = load_config(BASE_DIR / args.config)

    if args.weekly_report:
        setup_logging(config)
        logger = logging.getLogger("main")
        discord_cfg = config.get("discord", {})
        webhook_url = discord_cfg.get("webhook_url", "")
        dedup_cfg = config.get("dedup", {})
        history_path = BASE_DIR / dedup_cfg.get("history_file", "data/sent_articles.json")

        report = generate_weekly_report(config, history_path)
        if report:
            send_weekly_report(webhook_url, report, discord_cfg.get("username", "AI 비서"))
        else:
            logger.info("리포트를 생성할 기사가 없습니다.")
        return

    run(config)


if __name__ == "__main__":
    main()
