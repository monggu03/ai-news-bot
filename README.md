# AI 뉴스비서

매일 뉴스를 자동 수집하고, AI로 요약해서 디스코드로 보내주는 봇입니다.

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![License](https://img.shields.io/badge/License-MIT-green)

## 주요 기능

- **뉴스 자동 수집** — 네이버 뉴스, Hacker News 등 원하는 사이트에서 CSS/RSS 기반 크롤링
- **AI 요약** — Groq API (무료)로 기사를 2~3문장 한국어 요약
- **중복 제거** — 이미 보낸 기사는 다시 보내지 않음
- **디스코드 알림** — 요약 포함된 깔끔한 Embed 메시지 전송
- **주간 리포트** — 매주 금요일 한 주간 뉴스 트렌드 분석 리포트
- **자동 실행** — Windows 작업 스케줄러로 매일 자동 실행

## 미리보기

> 🤖 **AI 비서 리포트** — 2026-03-24 07:30
>
> 📰 **네이버 뉴스 - IT/과학**
> 1. [기사 제목](링크)
>    > AI가 생성한 2~3문장 요약
> 2. ...

## 시작하기

### 1. 클론 및 설치

```bash
git clone https://github.com/your-username/ai-news-bot.git
cd ai-news-bot
pip install -r requirements.txt
```

### 2. 설정 파일 생성

```bash
cp config.example.yaml config.yaml
```

`config.yaml`을 열어서 아래 값을 채워주세요:

| 항목 | 설명 | 필수 |
|------|------|------|
| `discord.webhook_url` | 디스코드 웹훅 URL | ✅ |
| `summarizer.api_key` | Groq API 키 | AI 요약 사용 시 |

### 3. 디스코드 웹훅 만들기

1. 디스코드 서버에서 **서버 설정** → **연동** → **웹후크**
2. **새 웹후크 만들기** 클릭
3. 원하는 채널 선택 → **웹후크 URL 복사**
4. `config.yaml`의 `discord.webhook_url`에 붙여넣기

### 4. Groq API 키 발급 (무료)

> AI 요약 기능을 사용하지 않으려면 이 단계를 건너뛰고 `summarizer.enabled: false`로 두세요.

1. [console.groq.com](https://console.groq.com/) 접속 → 구글 계정으로 가입
2. **API Keys** → **Create API Key**
3. `config.yaml`의 `summarizer.api_key`에 붙여넣기
4. `summarizer.enabled`를 `true`로 변경

### 5. 실행

```bash
# 즉시 실행
python main.py

# 주간 리포트만 생성
python main.py --weekly-report
```

### 6. 자동 실행 등록 (선택)

관리자 권한으로 실행:

```bash
python setup_scheduler.py          # 등록 (매일 07:30)
python setup_scheduler.py --status # 상태 확인
python setup_scheduler.py --remove # 제거
```

실행 시간/요일은 `config.yaml`의 `schedule` 항목에서 변경할 수 있습니다.

## 설정 가이드

### 수집 사이트 추가

`config.yaml`의 `sites`에 원하는 사이트를 추가하세요:

```yaml
sites:
  - name: "사이트 이름"
    url: "https://example.com"
    type: css                    # css 또는 rss
    selector: "li.item"          # 항목 CSS 셀렉터
    title_selector: "a.title"    # 제목 CSS 셀렉터
    link_selector: "a.title"     # 링크 CSS 셀렉터
    max_items: 10                # 최대 수집 개수
    keywords: ["AI", "반도체"]   # 필터 키워드 (빈 리스트 = 전체)
```

### 주요 설정 항목

| 설정 | 기본값 | 설명 |
|------|--------|------|
| `schedule.time` | `"07:30"` | 매일 실행 시간 |
| `schedule.days` | 월~금 | 실행 요일 |
| `summarizer.enabled` | `false` | AI 요약 활성화 |
| `dedup.enabled` | `true` | 중복 제거 활성화 |
| `dedup.max_days` | `30` | 전송 이력 보관 기간 (일) |
| `weekly_report.enabled` | `true` | 주간 리포트 활성화 |
| `weekly_report.day` | `"fri"` | 리포트 생성 요일 |

## 프로젝트 구조

```
├── main.py                # 진입점
├── setup_scheduler.py     # Windows 작업 스케줄러 등록
├── config.example.yaml    # 설정 파일 템플릿
├── requirements.txt       # 의존성
├── core/                  # 핵심 모듈
│   ├── scraper.py         # 웹 수집 (CSS/RSS)
│   ├── summarizer.py      # AI 요약 (Groq)
│   ├── dedup.py           # 중복 제거
│   ├── notifier.py        # 디스코드 전송
│   └── report.py          # 주간 리포트
└── data/                  # 런타임 데이터 (자동 생성)
    ├── sent_articles.json # 전송 이력
    └── assistant.log      # 실행 로그
```

## 라이선스

MIT License
