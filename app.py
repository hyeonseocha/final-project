"""Lunch Brief - 오늘의 금융 뉴스 브리프 (Streamlit 한 페이지 앱).

실행: streamlit run app.py
"""

import os

import streamlit as st
from dotenv import load_dotenv

from llm import LLMError, pick_stories
from naver_news import NewsAPIError, collect_articles, get_window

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
# 3) 버튼: 기사 모으기 -> LLM 정리
# ---------------------------------------------------------------
if st.button("오늘의 브리프 가져오기", type="primary"):
    st.session_state.stories = []
    st.session_state.notice = ""

    try:
        with st.spinner("네이버 뉴스에서 기사를 모으는 중..."):
            articles = collect_articles()
        st.session_state.collected_count = len(articles)

        if not articles:
            start, end = get_window()
            st.session_state.notice = (
                f"{start:%m/%d %H:%M} ~ {end:%m/%d %H:%M}(한국 시간) 사이에 발행된 "
                "기사를 찾지 못했습니다. 잠시 뒤에 다시 시도해 주세요."
            )
        else:
            with st.spinner(f"기사 {len(articles)}건을 정리하는 중... (10~30초)"):
                st.session_state.stories = pick_stories(articles)
            if not st.session_state.stories:
                st.session_state.notice = (
                    "조건에 맞는 좋은 이야기를 찾지 못했습니다. 잠시 뒤에 다시 시도해 주세요."
                )

    except (NewsAPIError, LLMError) as exc:
        st.session_state.notice = str(exc)
    except Exception as exc:  # 예상하지 못한 오류도 화면에 안내한다
        st.session_state.notice = (
            f"예상하지 못한 문제가 생겼습니다({exc.__class__.__name__}). "
            "잠시 뒤에 다시 시도해 주세요."
        )

# ---------------------------------------------------------------
# 4) 결과 카드
# ---------------------------------------------------------------
if st.session_state.notice:
    st.info(st.session_state.notice)

stories = st.session_state.stories
if stories:
    st.caption(
        f"기사 {st.session_state.collected_count}건 수집 → 이야기 {len(stories)}개 선정"
    )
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

    st.caption(
        "이 브리프는 기사 제목과 짧은 요약만으로 만들었습니다. 기사 전문은 사용하지 않습니다."
    )