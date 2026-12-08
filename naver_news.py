"""네이버 뉴스 검색 API로 금융 기사를 모으고, 발행 시각으로 걸러 주는 모듈."""

from __future__ import annotations

import html
import os
import re
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()

NAVER_NEWS_URL = "https://naverapihub.apigw.ntruss.com/search/v1/news"

# 기본 검색어: 여러 개를 돌면서 기사를 모은다.
KEYWORDS = ["금융", "인터넷은행", "핀테크", "금리"]

# 사이드바에서 고를 수 있는 검색어 전체 목록 (기본 검색어 + 자주 찾는 주제)
ALL_KEYWORDS = KEYWORDS + [
    "저축은행",
    "보험",
    "신용카드",
    "환율",
    "청약",
    "주택담보대출",
    "간편결제",
    "가상자산",
]

DISPLAY = 100        # 네이버 API 한 번에 받을 수 있는 최대 건수
MAX_PAGES = 2        # 검색어당 최대 2페이지(=200건)까지만 본다
REQUEST_TIMEOUT = 10  # 초

KST = timezone(timedelta(hours=9))
WINDOW_START_HOUR = 9    # 어제 09:00 부터
WINDOW_END_HOUR = 11     # 오늘 11:00 까지 (그 뒤에 실행하면 실행 시각까지)


class NewsAPIError(Exception):
    """네이버 뉴스 API 호출 문제를 사용자에게 그대로 보여주기 위한 오류."""


def _credentials() -> tuple[str, str]:
    """NAVER API HUB(NCP)의 API Gateway 키를 읽는다.

    - NAVER_API_KEY_ID     : 콘솔의 Client ID     (헤더 X-NCP-APIGW-API-KEY-ID)
    - NAVER_API_KEY        : 콘솔의 Client Secret (헤더 X-NCP-APIGW-API-KEY)
    """
    key_id = (os.getenv("NAVER_API_KEY_ID") or "").strip()
    key = (os.getenv("NAVER_API_KEY") or "").strip()
    if not key_id or not key:
        raise NewsAPIError(
            "네이버 API 키가 없습니다. 프로젝트 폴더의 .env 파일에 "
            "NAVER_API_KEY_ID 와 NAVER_API_KEY 값을 채운 뒤 다시 시도해 주세요."
        )
    return key_id, key


def _clean(text: str) -> str:
    """네이버가 섞어 주는 <b> 태그와 HTML 엔티티(&quot; 등)를 없앤다."""
    without_tags = re.sub(r"<[^>]+>", "", text or "")
    return html.unescape(without_tags).strip()


def get_window(now: datetime | None = None) -> tuple[datetime, datetime]:
    """기사를 남길 발행 시각 구간: 어제 09:00 ~ (오늘 11:00 또는 실행 시각).

    점심에 보는 브리프라 구간 끝은 오늘 11:00 이다. 다만 11:00 이 지난 뒤에 실행하면
    '지금'까지로 늘린다. 이렇게 하지 않으면 오후에는 최신 기사가 모두 구간 밖이라
    (기사가 많은 검색어일수록) 모아지는 기사가 0건이 된다.
    """
    now = now or datetime.now(KST)
    end = now.replace(hour=WINDOW_END_HOUR, minute=0, second=0, microsecond=0)
    if now > end:
        end = now.replace(microsecond=0)
    start = (now - timedelta(days=1)).replace(
        hour=WINDOW_START_HOUR, minute=0, second=0, microsecond=0
    )
    return start, end


def _to_kst(pub_date: str) -> datetime | None:
    """네이버의 pubDate(RFC 822) 문자열을 한국 시간 datetime 으로 바꾼다."""
    try:
        parsed = parsedate_to_datetime(pub_date or "")
    except (TypeError, ValueError):
        return None
    if parsed is None:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=KST)
    return parsed.astimezone(KST)


def _search_page(
    keyword: str, page: int, client_id: str, client_secret: str
) -> list[dict[str, Any]]:
    """검색어 하나에 대해 한 페이지를 요청한다."""
    params = {
        "query": keyword,
        "display": DISPLAY,
        "start": (page - 1) * DISPLAY + 1,
        "sort": "date",  # 최신순
    }
    headers = {
        "X-NCP-APIGW-API-KEY-ID": client_id,
        "X-NCP-APIGW-API-KEY": client_secret,
    }

    try:
        response = requests.get(
            NAVER_NEWS_URL, params=params, headers=headers, timeout=REQUEST_TIMEOUT
        )
    except requests.RequestException as exc:
        raise NewsAPIError(
            "네이버 뉴스 API에 연결하지 못했습니다. 인터넷 연결을 확인해 주세요. "
            f"({exc.__class__.__name__})"
        ) from exc

    if response.status_code == 401:
        raise NewsAPIError(
            "네이버 API 키가 올바르지 않습니다(401). "
            ".env 의 NAVER_API_KEY_ID / NAVER_API_KEY 를 다시 확인해 주세요."
        )
    if response.status_code == 403:
        raise NewsAPIError(
            "NAVER API HUB 에서 '뉴스(NAVER 검색)' 이용 신청이 되어 있지 않거나(403) "
            "키 권한이 없습니다. NCP 콘솔 > NAVER API HUB 에서 이용 신청 상태를 확인해 주세요."
        )
    if response.status_code == 429:
        raise NewsAPIError(
            "네이버 API 호출 한도를 넘었습니다(429). 잠시 뒤에 다시 시도해 주세요."
        )
    if response.status_code != 200:
        raise NewsAPIError(
            f"네이버 뉴스 API 오류가 발생했습니다({response.status_code}). "
            "잠시 뒤에 다시 시도해 주세요."
        )

    try:
        return response.json().get("items", [])
    except ValueError as exc:
        raise NewsAPIError("네이버 뉴스 API 응답을 읽지 못했습니다.") from exc


def collect_articles(
    keywords: list[str] | None = None, now: datetime | None = None
) -> list[dict[str, Any]]:
    """검색어 여러 개로 기사를 모아 중복을 없애고, 발행 시각이 구간 안인 것만 돌려준다.

    keywords 를 주지 않으면 기본 검색어(KEYWORDS)를 쓴다. 빈 목록이면 안내 오류를 낸다.
    돌려주는 각 기사는 id / title / description / url / published / keyword 를 갖는다.
    """
    search_terms = KEYWORDS if keywords is None else keywords
    search_terms = [str(keyword).strip() for keyword in search_terms if str(keyword).strip()]
    if not search_terms:
        raise NewsAPIError(
            "검색어가 하나도 없습니다. 화면 왼쪽 사이드바에서 관심 키워드를 1개 이상 골라 주세요."
        )

    client_id, client_secret = _credentials()
    window_start, window_end = get_window(now)

    collected: dict[str, dict[str, Any]] = {}

    for keyword in search_terms:
        for page in range(1, MAX_PAGES + 1):
            items = _search_page(keyword, page, client_id, client_secret)
            if not items:
                break

            oldest_on_page: datetime | None = None
            for item in items:
                published = _to_kst(item.get("pubDate", ""))
                if published is None:
                    continue
                if oldest_on_page is None or published < oldest_on_page:
                    oldest_on_page = published

                # 발행 시각 구간(어제 09:00 ~ 오늘 11:00 또는 지금) 밖이면 버린다.
                if not (window_start <= published <= window_end):
                    continue

                title = _clean(item.get("title", ""))
                url = (item.get("originallink") or item.get("link") or "").strip()
                if not title or not url:
                    continue

                key = f"{title}|{url}"
                if key in collected:
                    continue

                collected[key] = {
                    "title": title,
                    "description": _clean(item.get("description", "")),
                    "url": url,
                    "published": published.strftime("%Y-%m-%d %H:%M"),
                    "keyword": keyword,
                }

            # 이 페이지에서 가장 오래된 기사가 구간 시작보다도 이전이면 더 볼 필요가 없다.
            if oldest_on_page is not None and oldest_on_page < window_start:
                break

    articles = sorted(collected.values(), key=lambda a: a["published"], reverse=True)
    for index, article in enumerate(articles, start=1):
        article["id"] = index  # LLM 이 참조할 번호
    return articles