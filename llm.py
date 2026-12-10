"""OpenAI 호환 chat/completions 호출 모듈 (기본: DeepSeek, 대안: Gemini/Ollama).

공식 문서(api-docs.deepseek.com) 기준:
  - 엔드포인트: POST {LLM_BASE_URL}/chat/completions
  - 현재 모델명: deepseek-flash / deepseek-v4-pro
  - thinking 모드는 기본이 켜짐 → 이 앱은 끄고 쓴다({"thinking": {"type": "disabled"}})
    (thinking 을 끄면 temperature 가 실제로 반영된다.)
  - JSON 출력: response_format={"type": "json_object"}

LLM_BASE_URL 만 바꾸면 다른 OpenAI 호환 제공자도 쓸 수 있다.
  - Gemini: https://generativelanguage.googleapis.com/v1beta/openai  (모델 예: gemini-flash-lite-latest)
  - Ollama: http://localhost:11434/v1                                (모델 예: gpt-oss:20b)
  단, "thinking" 은 DeepSeek 전용 파라미터라 DeepSeek 일 때만 보낸다.
"""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any

import requests
from dotenv import load_dotenv

from prompts import build_prompt

load_dotenv()

REQUEST_TIMEOUT = 90   # 초 (요약 생성은 조금 걸릴 수 있다)
MAX_TOKENS = 3000      # 카드 5장 + 퀴즈 5개까지 담으려면 2000 으로는 잘릴 수 있다
TEMPERATURE = 0.3
MAX_ARTICLES = 40      # 프롬프트가 너무 커지지 않도록 최근 기사만 보낸다
MAX_LINKS = 3          # 카드 하나에 붙일 원문 링크 최대 개수 (프롬프트 지시를 못 지킬 때 대비)
MAX_QUIZ_OPTIONS = 3   # 용어 퀴즈 보기 개수 (3지선다)
MAX_RETRIES = 2        # 429/503(일시적 과부하)일 때 자동으로 다시 시도하는 횟수
RETRY_DELAYS = (2, 5)  # 재시도 전 대기 시간(초)
RETRY_STATUS = (429, 503)
FALLBACK_STATUS = (404, 429, 503)  # 이 상태면 다음 후보 모델(LLM_FALLBACK_MODELS)로 넘어간다


class LLMError(Exception):
    """LLM 호출/응답 처리 문제를 사용자에게 그대로 보여주기 위한 오류."""


def _settings() -> tuple[str, str, str]:
    """(.env 에서만) LLM_API_KEY, LLM_BASE_URL, LLM_MODEL 을 읽는다."""
    api_key = (os.getenv("LLM_API_KEY") or "").strip()
    base_url = (os.getenv("LLM_BASE_URL") or "").strip()
    model = (os.getenv("LLM_MODEL") or "").strip()

    missing = [
        name
        for name, value in (
            ("LLM_API_KEY", api_key),
            ("LLM_BASE_URL", base_url),
            ("LLM_MODEL", model),
        )
        if not value
    ]
    if missing:
        raise LLMError(
            "LLM 설정이 비어 있습니다: "
            + ", ".join(missing)
            + ". .env 파일에 값을 채운 뒤 다시 시도해 주세요. "
            "(예: DeepSeek 는 LLM_BASE_URL=https://api.deepseek.com, LLM_MODEL=deepseek-flash / "
            "Gemini 는 LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai, "
            "LLM_MODEL=gemini-flash-lite-latest)"
        )
    return api_key, base_url.rstrip("/"), model


def _fallback_models(primary: str) -> list[str]:
    """LLM_FALLBACK_MODELS(쉼표 구분)를 읽어 기본 모델을 뺀 후보 목록을 돌려준다."""
    raw = (os.getenv("LLM_FALLBACK_MODELS") or "").strip()
    if not raw:
        return []
    names = [name.strip() for name in raw.split(",") if name.strip()]
    return [name for name in names if name != primary]


def _request_json(prompt: str) -> dict[str, Any]:
    """프롬프트를 보내고 JSON(dict) 응답을 받는다.

    LLM_MODEL 이 과부하(503) · 한도초과(429) · 제공중단(404) 이면
    LLM_FALLBACK_MODELS 에 적힌 모델을 차례로 시도한다.
    """
    api_key, base_url, model = _settings()
    url = f"{base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    tried: list[str] = []
    for candidate in [model] + _fallback_models(model):
        body: dict[str, Any] = {
            "model": candidate,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": TEMPERATURE,
            "max_tokens": MAX_TOKENS,
            "response_format": {"type": "json_object"},
        }
        # "thinking" 은 DeepSeek 전용 파라미터다. 모르는 필드를 받으면 400 을 돌려주는
        # 제공자(Gemini, Ollama 등)가 있으므로 DeepSeek 일 때만 붙인다.
        if "deepseek" in base_url:
            body["thinking"] = {"type": "disabled"}

        reason = "호출 실패"
        # 200 인데 JSON 이 아닌 응답이 오는 경우가 드물게 있다 → 한 번만 다시 요청한다.
        for _attempt in range(2):
            response = _post_with_retry(url, headers, body)
            reason = str(response.status_code)
            if response.status_code != 200:
                break
            try:
                return _read_content(response)
            except LLMError:
                reason = "형식오류"
                continue
        # 401(키 오류) · 402(잔액 부족) 는 모델을 바꿔도 해결되지 않으므로 바로 알린다.
        if response.status_code != 200 and response.status_code not in FALLBACK_STATUS:
            _raise_for_status(response)
        tried.append(f"{candidate}({reason})")

    raise LLMError(
        "지금 사용할 수 있는 LLM 모델이 없습니다. 잠시 뒤에 다시 시도해 주세요. "
        f"(시도한 모델: {', '.join(tried)})"
    )


def _post_with_retry(
    url: str, headers: dict[str, str], body: dict[str, Any]
) -> requests.Response:
    """요청을 보낸다. 429/503 은 일시적인 경우가 많아 두 번까지 자동으로 다시 시도한다."""
    response: requests.Response | None = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            response = requests.post(
                url, headers=headers, json=body, timeout=REQUEST_TIMEOUT
            )
        except requests.RequestException as exc:
            raise LLMError(
                "LLM 서버에 연결하지 못했습니다. 인터넷 연결이나 LLM_BASE_URL 을 확인해 주세요. "
                f"({exc.__class__.__name__})"
            ) from exc
        if response.status_code in RETRY_STATUS and attempt < MAX_RETRIES:
            time.sleep(RETRY_DELAYS[attempt])
            continue
        break
    assert response is not None
    return response


def _raise_for_status(response: requests.Response) -> None:
    """200 이 아닌 응답을 사용자에게 그대로 보여줄 오류로 바꾼다."""
    if response.status_code == 401:
        raise LLMError("LLM API 키가 올바르지 않습니다(401). .env 의 LLM_API_KEY 를 확인해 주세요.")
    if response.status_code == 402:
        raise LLMError("LLM 계정 잔액이 부족합니다(402). 충전 후 다시 시도해 주세요.")
    if response.status_code == 429:
        raise LLMError("LLM 호출 한도를 넘었습니다(429). 잠시 뒤에 다시 시도해 주세요.")
    detail = response.text[:200].replace("\n", " ")
    raise LLMError(
        f"LLM 호출이 실패했습니다({response.status_code}). 잠시 뒤에 다시 시도해 주세요. ({detail})"
    )


def _read_content(response: requests.Response) -> dict[str, Any]:
    """200 응답에서 JSON 본문을 꺼내 dict 로 읽는다."""
    try:
        data = response.json()
        content = data["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise LLMError("LLM 응답 형식이 예상과 다릅니다. 잠시 뒤에 다시 시도해 주세요.") from exc
    return _loads_json(content)


def _loads_json(content: str) -> dict[str, Any]:
    """모델이 ```json ... ``` 로 감싸 보내는 경우까지 감안해 JSON 을 읽는다."""
    text = (content or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"```\s*$", "", text).strip()
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        preview = text[:80].replace("\n", " ") or "비어 있음"
        raise LLMError(
            "LLM 응답을 JSON 으로 읽지 못했습니다. 잠시 뒤에 다시 시도해 주세요. "
            f"(응답 앞부분: {preview})"
        ) from exc
    if not isinstance(parsed, dict):
        raise LLMError("LLM 응답이 JSON 객체가 아닙니다. 잠시 뒤에 다시 시도해 주세요.")
    return parsed


def _clean_quiz(raw: Any) -> dict[str, Any] | None:
    """LLM 이 만든 quiz 를 화면에서 쓸 수 있는 형태로 검증한다.

    보기가 정확히 3개이고, 서로 다른 값이며, 정답 위치가 0~2 일 때만 통과시킨다.
    하나라도 어긋나면 None 을 돌려주고 카드는 그대로 보여 준다('없어도 동작' 원칙).
    """
    if not isinstance(raw, dict):
        return None

    question = str(raw.get("question") or "").strip()
    options = raw.get("options")
    if not question or not isinstance(options, list):
        return None

    cleaned = [str(option).strip() for option in options]
    if len(cleaned) != MAX_QUIZ_OPTIONS:
        return None
    if any(not option for option in cleaned) or len(set(cleaned)) != MAX_QUIZ_OPTIONS:
        return None

    raw_index = raw.get("answer_index")
    # 모델이 "1" 같은 문자열을 보내는 경우가 흔해 받아 준다.
    # True/False 는 int 로 바뀌므로, 1.5 같은 실수도 정답 위치가 될 수 없으므로 거른다.
    if isinstance(raw_index, str) and raw_index.strip().isdigit():
        answer_index = int(raw_index.strip())
    elif isinstance(raw_index, int) and not isinstance(raw_index, bool):
        answer_index = raw_index
    else:
        return None
    if not 0 <= answer_index < MAX_QUIZ_OPTIONS:
        return None

    return {"question": question, "options": cleaned, "answer_index": answer_index}


def pick_stories(
    articles: list[dict],
    seen_titles: list[str] | None = None,
    disliked: list[str] | None = None,
    liked: list[str] | None = None,
) -> list[dict]:
    """기사 목록(제목+요약)을 LLM 에 보내 '오늘의 이야기' 카드 최대 5개를 받는다.

    seen_titles 는 지난번 브리프에서 다룬 이야기 제목으로, 같은 사건이 다시 뽑히지 않게 한다.
    disliked / liked 는 카드의 👎 / 👍 표시로, 피할 주제와 우선할 주제를 프롬프트에 넣는다.
    각 이야기의 quiz 는 검증을 통과한 경우에만 dict 로, 아니면 None 으로 담긴다.
    """
    if not articles:
        return []

    _settings()  # 키가 없으면 여기서 바로 안내 오류가 난다.

    # 기사 전문은 보내지 않는다: build_prompt 가 제목/description 만 넣는다.
    response = _request_json(
        build_prompt(
            articles[:MAX_ARTICLES],
            seen_titles=seen_titles,
            disliked=disliked,
            liked=liked,
        )
    )

    stories = response.get("stories")
    if not isinstance(stories, list):
        raise LLMError("LLM 응답에 'stories' 목록이 없습니다. 프롬프트를 확인해 주세요.")

    by_id = {article["id"]: article for article in articles}
    result: list[dict] = []

    for story in stories[:5]:
        if not isinstance(story, dict):
            continue
        title = str(story.get("title") or "").strip()
        if not title:
            continue

        links: list[dict[str, str]] = []
        seen_ids: set[int] = set()
        for raw_id in story.get("article_ids") or []:
            if len(links) >= MAX_LINKS:
                break
            try:
                article_id = int(raw_id)
            except (TypeError, ValueError):
                continue
            article = by_id.get(article_id)
            if article is None or article_id in seen_ids:
                continue
            seen_ids.add(article_id)
            links.append({"title": article["title"], "url": article["url"]})

        result.append(
            {
                "title": title,
                "summary": str(story.get("summary") or "").strip(),
                "term": str(story.get("term") or "").strip(),
                "why": str(story.get("why") or "").strip(),
                "quiz": _clean_quiz(story.get("quiz")),
                "links": links,
            }
        )

    return result