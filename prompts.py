"""LLM 에게 보낼 프롬프트.

★ 기사 선정 규칙을 바꾸고 싶으면 아래 PROMPT_TEMPLATE 하나만 고치면 됩니다. ★

이 파일은 "어떤 기사를 어떤 형식으로 정리할지"만 담당합니다.
LLM에는 기사 '제목'과 '짧은 요약(description)'만 전달되며, 기사 전문은 보내지 않습니다.
"""

import json

# 프롬프트 안에서 기사 목록이 들어갈 자리 (str.replace 로 치환하므로 JSON 예시의 중괄호와 충돌하지 않음)
ARTICLE_PLACEHOLDER = "{articles_json}"

# 지난번에 다룬 이야기 목록이 들어갈 자리 (기록이 없으면 빈 문자열로 치환된다)
SEEN_PLACEHOLDER = "{seen_block}"

# 사용자가 👎('별로') / 👍('도움됨')로 표시한 이야기 목록이 들어갈 자리
DISLIKED_PLACEHOLDER = "{disliked_block}"
LIKED_PLACEHOLDER = "{liked_block}"

PROMPT_TEMPLATE = """당신은 금융 뉴스를 아직 잘 챙겨 보지 않는 대학생에게
'오늘의 금융 브리프'를 만들어 주는 편집자입니다.

아래는 오늘 아침까지 발행된 기사들의 제목과 짧은 요약입니다.
기사 전문은 제공되지 않았습니다. 적혀 있는 내용만 근거로 판단하세요.

[기사 목록]
{articles_json}

[할 일]
1. 같은 사건을 다룬 기사는 하나의 이야기로 묶으세요.
2. 그중 최대 5개만 고르세요. 좋은 이야기가 5개보다 적으면 적은 만큼만 고르세요.
   (억지로 채우거나 비슷한 이야기를 중복해서 넣지 마세요.)
3. 고르는 기준 (위에 있을수록 우선):
   - 많은 사람에게 영향을 주는 큰 사건
   - 일상의 돈에 직접 영향이 있는 것 (월급, 대출, 금리, 수수료, 은행·앱 서비스, 카드, 환율)
   - 금융을 처음 배우는 사람도 이해할 수 있는 것
4. 다음은 제외하세요:
   - 주가 등락 속보, 특정 종목 시세, 투자의견·목표주가
   - 광고·홍보, 인사·부고, 채용 공고, 단순 행사 안내
   - 기사 목록에 근거가 없는 추측이나 전망
5. 아래는 지난번 브리프에서 이미 다룬 이야기입니다. 같은 사건·같은 회사를 다룬 이야기는
   다시 고르지 마세요. 새 사건이 없으면 5개보다 적어도 됩니다.
{seen_block}

6. 아래는 사용자가 '별로'라고 표시한 이야기입니다. 같은 회사·같은 주제는 다시 고르지 마세요.
{disliked_block}

7. 아래는 사용자가 '도움됨'이라고 표시한 이야기입니다. 같은 주제의 새 사건이 기사 목록에 있으면
   조금 더 우선해서 고르세요. (5번 규칙과 겹치면 7번을 따르세요 — 사용자가 원하는 주제입니다.)
{liked_block}

8. 각 이야기마다 그 이야기의 용어를 확인하는 3지선다 퀴즈를 1개씩 만드세요.
   - 문제와 보기는 [기사 목록]에 적힌 내용만 근거로 만드세요.
   - 보기는 3개, 그중 정답은 하나뿐이어야 합니다. 글자만 다르고 뜻이 같은 보기는 쓰지 마세요.
   - 그 이야기의 '용어'를 이해했는지 묻는 문제를 우선하세요. (숫자 암기보다 용어의 뜻)
     예: "카드에 나온 '위험가중치'의 뜻으로 알맞은 것은?" 처럼 용어의 의미를 묻는 문제.
     다만 기사 내용을 확인하는 문제가 더 자연스러우면 그렇게 내도 됩니다.
   - 숫자를 묻는 문제는 [기사 목록]에 그 숫자가 분명히 적혀 있을 때만 내세요.
   - "~하지 않는 것", "~아닌 것은?" 같은 부정형 문제는 내지 마세요. 항상 긍정형으로 물으세요.
     (초보자가 부정형을 놓쳐서 틀리면 학습에 도움이 되지 않습니다.)
   - 정답 위치(answer_index)는 0, 1, 2 중 하나이며, 문제마다 위치가 달라도 됩니다.

[출력 형식]
설명 문장이나 인사말, 코드블록 표시(```) 없이 아래 형태의 JSON 하나만 출력하세요.
{
  "stories": [
    {
      "title": "이야기 제목 (한국어, 30자 이내, 기사 제목을 그대로 베끼지 말고 쉽게)",
      "summary": "2~3줄 요약. 문장마다 줄바꿈(\\n)으로 구분하고 전체 3문장을 넘기지 마세요.",
      "term": "어려운 용어 하나: 초보자도 이해할 수 있는 한 줄 설명",
      "why": "왜 중요한가 한 줄 (일상의 돈과 어떻게 연결되는지)",
      "quiz": {
        "question": "이 이야기의 용어를 확인하는 3지선다 문제 (한국어 한 문장)",
        "options": ["보기 1", "보기 2", "보기 3"],
        "answer_index": 0
      },
      "article_ids": [1, 4]
    }
  ]
}

[반드시 지킬 것]
- 모든 출력은 한국어로 쓰세요.
- 기사 제목·요약에 없는 숫자, 인물, 회사명, 날짜를 만들어내지 마세요.
- article_ids 에는 [기사 목록]에 실제로 존재하는 id 만 넣으세요.
- article_ids 에는 그 이야기를 가장 잘 보여 주는 기사 1~3개만 넣으세요. (링크가 너무 많으면 읽기 어렵습니다.)
- quiz 의 options 는 정확히 3개, answer_index 는 0~2 사이의 정수입니다.
- 이야기 개수는 1개 이상 5개 이하입니다.
"""


def _block(titles: list[str] | None, limit: int = 40) -> str:
    """제목 목록을 프롬프트에 넣을 '- 항목' 목록으로 만든다. 없으면 빈 문자열."""
    if not titles:
        return ""
    recent = [str(title).strip() for title in titles[:limit] if str(title).strip()]
    if not recent:
        return ""
    return "\n" + "\n".join(f"   - {title}" for title in recent)


def build_prompt(
    articles: list[dict],
    seen_titles: list[str] | None = None,
    disliked: list[str] | None = None,
    liked: list[str] | None = None,
) -> str:
    """기사 목록(제목+요약만)을 프롬프트에 채워 넣는다.

    - seen_titles: 지난번에 다룬 이야기 → 같은 사건을 다시 고르지 않게 한다.
    - disliked   : 사용자가 👎 한 이야기 → 같은 주제를 피한다.
    - liked      : 사용자가 👍 한 이야기 → 같은 주제를 우선 고려한다.
    """
    payload = [
        {
            "id": article["id"],
            "title": article["title"],
            "description": article["description"],
        }
        for article in articles
    ]
    articles_json = json.dumps(payload, ensure_ascii=False, indent=1)

    # 순서가 중요하다: 빈 자리를 먼저 채우고, 기사 목록은 맨 마지막에 넣는다.
    # (기사 제목에 우연히 자리표시자와 같은 글자가 있어도 치환되지 않도록)
    prompt = PROMPT_TEMPLATE.replace(SEEN_PLACEHOLDER, _block(seen_titles))
    prompt = prompt.replace(DISLIKED_PLACEHOLDER, _block(disliked))
    prompt = prompt.replace(LIKED_PLACEHOLDER, _block(liked))
    return prompt.replace(ARTICLE_PLACEHOLDER, articles_json)