"""
Windows 작업 스케줄러 등록 스크립트
매일 지정된 시간에 AI 비서를 자동 실행하도록 설정합니다.

사용법: 관리자 권한으로 실행
  python setup_scheduler.py          # 작업 등록
  python setup_scheduler.py --remove # 작업 제거
  python setup_scheduler.py --status # 상태 확인
"""

import argparse
import subprocess
import sys
from pathlib import Path

import yaml

TASK_NAME = "AI_Assistant_Daily"
BASE_DIR = Path(__file__).parent
CONFIG_PATH = BASE_DIR / "config.yaml"

DAY_MAP = {
    "mon": "MON", "tue": "TUE", "wed": "WED",
    "thu": "THU", "fri": "FRI", "sat": "SAT", "sun": "SUN",
}


def _load_schedule_config() -> dict:
    """config.yaml에서 스케줄 설정을 로드합니다."""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
        return config.get("schedule", {})
    except Exception:
        return {}


def register_task():
    """Windows 작업 스케줄러에 작업을 등록합니다."""
    schedule = _load_schedule_config()
    time = schedule.get("time", "07:30")
    days_list = schedule.get("days", [])
    days = ",".join(DAY_MAP.get(d.lower(), d.upper()) for d in days_list) if days_list else "MON,TUE,WED,THU,FRI"

    python_path = sys.executable
    script_path = BASE_DIR / "main.py"

    cmd = [
        "schtasks", "/Create",
        "/TN", TASK_NAME,
        "/TR", f'"{python_path}" "{script_path}"',
        "/SC", "WEEKLY",
        "/D", days,
        "/ST", time,
        "/F",
    ]

    print(f"작업 스케줄러에 등록 중...")
    print(f"  작업 이름: {TASK_NAME}")
    print(f"  실행 시간: {time}")
    print(f"  실행 요일: {days}")
    print(f"  Python: {python_path}")
    print(f"  스크립트: {script_path}")
    print()

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            print("작업 등록 성공!")
        else:
            print(f"작업 등록 실패: {result.stderr}")
            if "액세스가 거부" in result.stderr or "Access" in result.stderr:
                print("\n관리자 권한으로 다시 실행해주세요.")
    except FileNotFoundError:
        print("schtasks 명령을 찾을 수 없습니다. Windows 환경인지 확인해주세요.")


def remove_task():
    """작업 스케줄러에서 작업을 제거합니다."""
    try:
        result = subprocess.run(["schtasks", "/Delete", "/TN", TASK_NAME, "/F"],
                                capture_output=True, text=True)
        print(f"작업 제거 완료!" if result.returncode == 0 else f"작업 제거 실패: {result.stderr}")
    except FileNotFoundError:
        print("schtasks 명령을 찾을 수 없습니다.")


def show_status():
    """현재 등록된 작업 상태를 표시합니다."""
    try:
        result = subprocess.run(["schtasks", "/Query", "/TN", TASK_NAME, "/V", "/FO", "LIST"],
                                capture_output=True, text=True)
        if result.returncode == 0:
            print(result.stdout)
        else:
            print(f"작업 '{TASK_NAME}'이(가) 등록되어 있지 않습니다.")
    except FileNotFoundError:
        print("schtasks 명령을 찾을 수 없습니다.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI 비서 Windows 작업 스케줄러 설정")
    parser.add_argument("--remove", action="store_true", help="작업 제거")
    parser.add_argument("--status", action="store_true", help="상태 확인")
    args = parser.parse_args()

    if args.remove:
        remove_task()
    elif args.status:
        show_status()
    else:
        register_task()
