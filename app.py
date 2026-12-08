"""Lunch Brief - 오늘의 금융 뉴스 브리프 (Streamlit 한 페이지 앱).

실행: streamlit run app.py
"""

import os

import streamlit as st
from dotenv import load_dotenv

from llm import LLMError, pick_stories
from naver_news import (
    ALL_KEYWORDS,
    KEYWORDS,
    NewsAPIError,
    collect_articles,
    get_window,
)
from store import (
    add_feedback,
    add_seen,
    clear_feedback,
    clear_seen,
    load_feedback,
    load_seen,
)

load_dotenv()

REQUIRED_ENV = [
    ("NAVER_API_KEY_ID", "NAVER API HUB Client ID (X-NCP-APIGW-API-KEY-ID)"),
    ("NAVER_API_KEY", "NAVER API HUB Client Secret (X-NCP-APIGW-API-KEY)"),
    ("LLM_API_KEY", "LLM API 키 (Gemini 무료 티어: aistudio.google.com/apikey)"),
    ("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai (Gemini)"),
    ("LLM_MODEL", "gemini-flash-lite-latest (또는 deepseek-flash)"),
]

st.set_page_config(page_title="Lunch Brief", page_icon="🍱", layout="centered")

st.title("🍱 Lunch Brief")
st.caption("금융 뉴스를 아직 안 보는 사람을 위한, 오늘의 금융 브리프 최대 5개")

# ---------------------------------------------------------------
# 1) 키가 없으면 앱을 죽이지 않고 안내만 보여준다.
# ---------------------------------------------------------------
missing = [
    (name, hint)
    for name, hint in REQUIRED_ENV
    if not (os.getenv(name) or "").strip()
]

if missing:
    st.warning("아직 API 키 설정이 끝나지 않았습니다. 아래 값들을 .env 파일에 채워 주세요.")
    st.code("\n".join(f"{name}=" for name, _ in missing), language="bash")
    st.markdown(
        "**설정 순서**\n"
        "1. 프로젝트 폴더에서 `.env.example` 을 `.env` 로 복사합니다. "
        "(PowerShell: `copy .env.example .env`)\n"
        "2. 아래 값을 채웁니다.\n"
        "3. 앱을 다시 실행합니다."
    )
    st.table(
        {
            "환경 변수": [name for name, _ in REQUIRED_ENV],
            "넣을 값": [hint for _, hint in REQUIRED_ENV],
        }
    )
    st.stop()

# ---------------------------------------------------------------
# 2) 화면 상태
# ---------------------------------------------------------------
if "stories" not in st.session_state:
    st.session_state.stories = []
if "collected_count" not in st.session_state:
    st.session_state.collected_count = 0
if "notice" not in st.session_state:
    st.session_state.notice = ""

# ---------------------------------------------------------------
# 3) 사이드바: 관심 키워드 · 지난번 기록 (같은 이야기가 또 나오지 않게)
# ---------------------------------------------------------------
with st.sidebar:
    st.subheader("설정")
    picked_keywords = st.multiselect(
        "관심 키워드",
        ALL_KEYWORDS,
        default=KEYWORDS,
        help="이 검색어들로 기사를 모읍니다. 1개 이상 골라 주세요.",
    )
    avoid_seen = st.toggle(
        "지난번과 겹치지 않게",
        value=True,
        help=(
            "지난번 브리프에서 다룬 이야기는 다음 브리프에서 다시 고르지 않습니다. "
            "끄면 이번 결과도 기록하지 않습니다."
        ),
    )
    seen_titles = load_seen() if avoid_seen else []
    if avoid_seen and seen_titles:
        st.caption(f"기억 중인 지난 이야기 {len(seen_titles)}개")
        if st.button("지난 기록 지우기"):
            clear_seen()
            st.rerun()
    elif avoid_seen:
        st.caption("아직 기록이 없습니다. 브리프를 만들면 자동으로 쌓입니다.")

    # 카드의 👍/👎 는 다음 브리프의 주제 선정에 반영된다.
    feedback = load_feedback()
    liked_titles = feedback["like"]
    disliked_titles = feedback["dislike"]
    if disliked_titles or liked_titles:
        st.caption(
            f"👍 {len(liked_titles)}개 · 👎 {len(disliked_titles)}개 반영됨"
            " (다음 브리프부터 주제 선정에 반영)"
        )
        if st.button("👍/👎 기록 지우기"):
            clear_feedback()
            st.rerun()

# ---------------------------------------------------------------
# 4) 버튼: 기사 모으기 -> LLM 정리
# ---------------------------------------------------------------
if not picked_keywords:
    st.info("관심 키워드를 1개 이상 골라 주세요. (왼쪽 사이드바)")

if st.button(
    "오늘의 브리프 가져오기", type="primary", disabled=not picked_keywords
):
    st.session_state.stories = []
    st.session_state.notice = ""

    try:
        with st.spinner("네이버 뉴스에서 기사를 모으는 중..."):
            articles = collect_articles(keywords=picked_keywords)
        st.session_state.collected_count = len(articles)

        if not articles:
            start, end = get_window()
            st.session_state.notice = (
                f"{start:%m/%d %H:%M} ~ {end:%m/%d %H:%M}(한국 시간) 사이에 발행된 "
                "기사를 찾지 못했습니다. 잠시 뒤에 다시 시도해 주세요."
            )
        else:
            with st.spinner(f"기사 {len(articles)}건을 정리하는 중... (10~30초)"):
                st.session_state.stories = pick_stories(
                    articles,
                    seen_titles=seen_titles,
                    disliked=disliked_titles,
                    liked=liked_titles,
                )
            if not st.session_state.stories:
                st.session_state.notice = (
                    "조건에 맞는 좋은 이야기를 찾지 못했습니다. 잠시 뒤에 다시 시도해 주세요."
                )
            elif avoid_seen:
                # 다음 브리프에서 같은 사건을 다시 고르지 않도록 제목을 기억해 둔다.
                add_seen([story["title"] for story in st.session_state.stories])

    except (NewsAPIError, LLMError) as exc:
        st.session_state.notice = str(exc)
    except Exception as exc:  # 예상하지 못한 오류도 화면에 안내한다
        st.session_state.notice = (
            f"예상하지 못한 문제가 생겼습니다({exc.__class__.__name__}). "
            "잠시 뒤에 다시 시도해 주세요."
        )

# ---------------------------------------------------------------
# 5) 결과 카드
# ---------------------------------------------------------------
if st.session_state.notice:
    st.info(st.session_state.notice)

stories = st.session_state.stories
if stories:
    line = f"기사 {st.session_state.collected_count}건 수집 → 이야기 {len(stories)}개 선정"
    if seen_titles:
        line += f" · 지난번 이야기 {len(seen_titles)}개는 제외"
    st.caption(line)
    for index, story in enumerate(stories, start=1):
        with st.container(border=True):
            st.subheader(f"{index}. {story['title']}")
            if story["summary"]:
                st.markdown(story["summary"].replace("\n", "  \n"))
            if story["term"]:
                st.markdown(f"**용어** · {story['term']}")
            if story["why"]:
                st.markdown(f"**왜 중요한가** · {story['why']}")

            if story["links"]:
                st.markdown("**원문 링크**")
                for link in story["links"]:
                    label = (
                        link["title"].replace("[", "(").replace("]", ")").replace("|", "/")
                    )
                    if len(label) > 60:
                        label = label[:60] + "…"
                    st.markdown(f"- [{label}]({link['url']})")
            else:
                st.caption("원문 링크를 찾지 못했습니다.")

            col_like, col_dislike = st.columns(2)
            if col_like.button("👍 도움됨", key=f"like_{index}"):
                add_feedback(story["title"], "like")
                st.session_state.notice = (
                    "👍 기록했습니다. 다음 브리프에서 비슷한 주제를 조금 더 우선해서 고릅니다."
                )
                st.rerun()
            if col_dislike.button("👎 별로", key=f"dislike_{index}"):
                add_feedback(story["title"], "dislike")
                st.session_state.notice = (
                    "👎 기록했습니다. 다음 브리프에서는 같은 주제를 피합니다."
                )
                st.rerun()

    st.caption(
        "👍/👎 는 다음 브리프부터 반영됩니다. "
        "이 브리프는 기사 제목과 짧은 요약만으로 만들었습니다. 기사 전문은 사용하지 않습니다."
    )