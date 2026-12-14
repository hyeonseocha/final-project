# Lunch Brief

금융 뉴스를 아직 챙겨 보지 않는 사람을 위한 **개인용** 하루 금융 브리프 웹앱입니다.
"오늘의 브리프 가져오기" 버튼을 누르면 네이버 뉴스에서 최근 기사를 모아, LLM 이 최대 5개의
이야기 카드(2~3줄 요약 + 용어 설명 + 왜 중요한가 + 원문 링크 + 3지선다 용어 퀴즈)로 정리해 줍니다.

기사 **전문은 사용하지 않습니다.** 제목과 짧은 요약(description)만 LLM 에 전달하고, 화면에도 표시하지 않습니다.

매일 쓸수록 좋아집니다. 사이드바의 **"지난번과 겹치지 않게"**(기본 켜짐)를 켜 두면 지난번 브리프에서
다룬 이야기는 다음 브리프에서 다시 나오지 않습니다. **관심 키워드**(기본 4개, 최대 12개 중 선택)로
내가 보고 싶은 주제만 골라 받아 볼 수 있습니다.

카드마다 있는 **👍 도움됨 / 👎 별로** 를 누르면 그 선택이 다음 브리프의 주제 선정에 반영됩니다.
👎 한 이야기와 같은 주제는 피하고, 👍 한 주제는 조금 더 우선해서 고릅니다.

카드마다 **📝 이 용어, 기억나요?** 퀴즈(3지선다)가 접혀 있습니다. 펼쳐서 답을 고르면 바로 채점되고
한 줄 해설이 붙습니다. 푼 문제와 정답은 `data/log.csv` 에 쌓여, 화면 아래에
**"연속 3일째 · 용어 정답률 73%"** 처럼 표시됩니다.
기록은 `data/` 폴더에만 저장되고 커밋되지 않습니다.

> 기획 의도(차별점)와 앞으로의 개발 계획(1~5단계, 7일 일정)은 **[PLAN.md](PLAN.md)** 에 정리되어 있습니다.
>
> 발표 자료(2분 · 데모 시연 포함): 대본·타임라인 **[docs/PRESENTATION.md](docs/PRESENTATION.md)** ·
> 슬라이드 **[docs/presentation.html](docs/presentation.html)** (더블클릭 → `←` `→` 이동, `F` 전체화면, `P` 인쇄로 PDF)
>
> 영어판: **[docs/presentation_en.pptx](docs/presentation_en.pptx)** (PowerPoint 16:9 가로, `F5` 발표) ·
> 대본 **[docs/PRESENTATION_en.md](docs/PRESENTATION_en.md)**
>
> 대본만 텍스트 파일로: **[docs/script_ko.txt](docs/script_ko.txt)** (한국어) ·
> **[docs/script_en.txt](docs/script_en.txt)** (English)

## 준비물

- Python 3.10 이상
- 네이버 클라우드 플랫폼(NAVER API HUB) Application 인증 정보 (Client ID / Client Secret)
- LLM API 키 (Gemini 무료 티어 권장 / DeepSeek 유료 / Ollama 로컬)

## 1. 설치

```powershell
cd c:\Users\sk408\Documents\mas1004-final
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

> PowerShell 에서 Activate 가 막히면: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` 후 다시 실행

## 2. `.env` 설정

```powershell
copy .env.example .env
```

`.env` 를 열고 5개 값을 채웁니다. (`.env` 는 `.gitignore` 에 있어 커밋되지 않습니다)

| 변수 | 넣을 값 |
|---|---|
| `NAVER_API_KEY_ID` | NAVER API HUB Application 의 **Client ID** (`X-NCP-APIGW-API-KEY-ID`) |
| `NAVER_API_KEY` | NAVER API HUB Application 의 **Client Secret** (`X-NCP-APIGW-API-KEY`) |
| `LLM_API_KEY` | LLM API 키 (Gemini: aistudio.google.com/apikey 에서 무료 발급) |
| `LLM_BASE_URL` | `https://generativelanguage.googleapis.com/v1beta/openai` (Gemini) |
| `LLM_MODEL` | `gemini-flash-lite-latest` |
| `LLM_FALLBACK_MODELS` | (선택) 위 모델이 과부하/제공중단이면 차례로 시도할 모델. 예: `gemini-3.5-flash-lite,gemini-3.1-flash-lite` |

> 뉴스는 네이버 클라우드 플랫폼 **NAVER API HUB** 의 `뉴스 (NAVER 검색)` API 를 사용합니다.
> 호출 주소: `https://naverapihub.apigw.ntruss.com/search/v1/news` (`.json` 확장자 없음)

> LLM 은 **OpenAI 호환 `/chat/completions`** 규격이면 제공자를 바꿀 수 있습니다. `.env` 만 수정하면 됩니다.
>
> | 제공자 | `LLM_BASE_URL` | `LLM_MODEL` | 비용 |
> |---|---|---|---|
> | Gemini (권장) | `https://generativelanguage.googleapis.com/v1beta/openai` | `gemini-flash-lite-latest` | 무료 티어 |
> | DeepSeek | `https://api.deepseek.com` | `deepseek-flash` | 유료(1회 약 4~8원) |
> | Ollama (로컬) | `http://localhost:11434/v1` | `gpt-oss:20b` | 무료(모델 다운로드 필요) |
>
> `thinking` 파라미터는 DeepSeek 전용이라 DeepSeek 일 때만 전송합니다.
>
> 과부하(503)·한도초과(429)는 자동으로 두 번 다시 시도하고, 그래도 안 되면 `LLM_FALLBACK_MODELS` 의
> 모델로 넘어갑니다. (제공이 끝난 404 모델도 다음 후보로 넘어감) 모두 실패하면 화면에 안내만 하고 앱은 죽지 않습니다.

값이 비어 있으면 앱은 죽지 않고, 무엇을 채워야 하는지 화면에 안내합니다.

## 3. 실행

```powershell
streamlit run app.py
```

브라우저에서 `http://localhost:8501` 이 열립니다. **"오늘의 브리프 가져오기"** 버튼을 누르세요.

## 동작 방식

1. 사이드바에서 고른 **관심 키워드** 로 네이버 뉴스 검색 (최신순 · 기본값 `금융`, `인터넷은행`, `핀테크`, `금리`)
2. 발행 시각이 **어제 09:00 ~ 오늘 11:00 (한국 시간)** 인 기사만 남김
   (11:00 이 지난 뒤에 실행하면 '지금'까지로 늘어남)
3. 제목 + 짧은 요약만 LLM 에 전달 → 같은 사건 묶기, 최대 5개 선정, 주가 속보 제외
   (지난번에 다룬 이야기 제외 · 👎 한 주제는 회피 · 👍 한 주제는 우선)
4. 카드로 표시 + 원문 링크 (좋은 이야기가 5개보다 적으면 있는 만큼만)
5. 카드의 👍/👎 는 `data/feedback.json` 에 쌓여 **다음 브리프**부터 반영
6. 카드의 **📝 이 용어, 기억나요?** 를 펼쳐 3지선다 퀴즈를 풀면 바로 채점 + 해설
7. 브리프를 만든 날과 퀴즈 정답이 `data/log.csv` 에 쌓여 **연속일수 · 용어 정답률**로 표시
   (`연속 3일째 · 용어 정답률 73%`, 지우기는 사이드바의 "학습 기록 지우기")

| 기록 파일 | 쌓이는 내용 |
|---|---|
| `data/seen.json` | 지난번에 다룬 이야기 제목 (중복 제외) |
| `data/feedback.json` | 카드 👍/👎 제목 (주제 선정 반영) |
| `data/log.csv` | `날짜, 시각, 종류(run/quiz), 수집 기사 수, 카드 수, 제목, 정답 여부` |

## 파일 구조

| 파일 | 역할 |
|---|---|
| `app.py` | Streamlit 한 페이지 화면 (버튼, 카드, 퀴즈, 지표) |
| `naver_news.py` | 네이버 뉴스 검색 + 시간 필터 |
| `prompts.py` | **기사 선정 규칙 프롬프트** (여기만 고치면 됨) |
| `llm.py` | LLM 호출(OpenAI 호환) 및 JSON 파싱 |
| `store.py` | `data/` 기록 저장 (지난번 이야기 · 👍/👎 · 학습 기록) |
| `.env.example` | 환경 변수 템플릿 (값 비어 있음) |
| `requirements.txt` | 필요한 패키지 |