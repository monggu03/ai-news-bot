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


def _build_task_xml(python_path: str, script_path: str, time: str, days_list: list) -> str:
    """절전 해제 옵션이 포함된 작업 스케줄러 XML을 생성합니다."""
    day_elements = "\n".join(f"            <{DAY_MAP.get(d.lower(), d.upper()[:1] + d.lower()[1:])} />"
                             for d in days_list) if days_list else "\n".join(
        f"            <{d} />" for d in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])

    # XML의 DaysOfWeek는 영문 전체 이름 사용
    day_full = {
        "MON": "Monday", "TUE": "Tuesday", "WED": "Wednesday",
        "THU": "Thursday", "FRI": "Friday", "SAT": "Saturday", "SUN": "Sunday",
    }
    day_elements = "\n".join(
        f"            <{day_full.get(DAY_MAP.get(d.lower(), d.upper()), d)} />"
        for d in days_list
    ) if days_list else "\n".join(
        f"            <{d} />" for d in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    )

    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>2026-03-24T{time}:00</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByWeek>
        <DaysOfWeek>
{day_elements}
        </DaysOfWeek>
        <WeeksInterval>1</WeeksInterval>
      </ScheduleByWeek>
    </CalendarTrigger>
  </Triggers>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>true</AllowHardTerminate>
    <ExecutionTimeLimit>PT1H</ExecutionTimeLimit>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <WakeToRun>true</WakeToRun>
  </Settings>
  <Actions>
    <Exec>
      <Command>{python_path}</Command>
      <Arguments>"{script_path}"</Arguments>
      <WorkingDirectory>{Path(script_path).parent}</WorkingDirectory>
    </Exec>
  </Actions>
</Task>"""


def register_task():
    """Windows 작업 스케줄러에 작업을 등록합니다. (절전 해제 지원)"""
    schedule = _load_schedule_config()
    time = schedule.get("time", "07:30")
    days_list = schedule.get("days", [])
    days_display = ",".join(DAY_MAP.get(d.lower(), d.upper()) for d in days_list) if days_list else "MON,TUE,WED,THU,FRI"

    python_path = sys.executable
    script_path = BASE_DIR / "main.py"

    print(f"작업 스케줄러에 등록 중...")
    print(f"  작업 이름: {TASK_NAME}")
    print(f"  실행 시간: {time}")
    print(f"  실행 요일: {days_display}")
    print(f"  절전 해제: 활성화")
    print(f"  Python: {python_path}")
    print(f"  스크립트: {script_path}")
    print()

    # XML 파일 생성
    xml_content = _build_task_xml(str(python_path), str(script_path), time, days_list)
    xml_path = BASE_DIR / "data" / "task_schedule.xml"
    xml_path.parent.mkdir(parents=True, exist_ok=True)
    xml_path.write_text(xml_content, encoding="utf-16")

    cmd = [
        "schtasks", "/Create",
        "/TN", TASK_NAME,
        "/XML", str(xml_path),
        "/F",
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            print("작업 등록 성공! (절전 모드에서도 자동 실행됩니다)")
        else:
            print(f"작업 등록 실패: {result.stderr}")
            if "액세스가 거부" in result.stderr or "Access" in result.stderr:
                print("\n관리자 권한으로 다시 실행해주세요.")
    except FileNotFoundError:
        print("schtasks 명령을 찾을 수 없습니다. Windows 환경인지 확인해주세요.")
    finally:
        if xml_path.exists():
            xml_path.unlink()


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
