"""로컬 기록 저장소 (data/ 폴더).

- '지난번에 다룬 이야기'를 기억해 두었다가 다음 브리프에서 같은 사건을 다시 고르지 않게 한다.
- 카드의 👍/👎 를 저장해 두었다가 다음 브리프에서 '별로'라고 한 주제를 피한다.
- 브리프를 만든 날과 퀴즈 채점 결과를 남겨 연속일수·정답률을 계산한다.

- 기록 파일은 저장소에 커밋하지 않는다(.gitignore 의 data/).
- 파일이 없거나 깨져 있어도 브리프 표시를 막지 않도록, 모든 입출력은 조용히 실패한다.
  (기록은 '있으면 좋은 것'이지 앱이 동작하기 위한 조건이 아니다.)
"""

from __future__ import annotations

import csv
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

DATA_DIR = Path(__file__).with_name("data")
SEEN_PATH = DATA_DIR / "seen.json"
FEEDBACK_PATH = DATA_DIR / "feedback.json"
LOG_PATH = DATA_DIR / "log.csv"

MAX_SEEN = 60  # 기억할 최근 이야기 제목 개수 (프롬프트가 길어지지 않도록 제한)
MAX_FEEDBACK = 20  # 👍/👎 각각 기억할 최근 이야기 제목 개수
FEEDBACK_KINDS = ("like", "dislike")  # 👍 / 👎

# 학습 기록(log.csv) 한 줄의 모양
LOG_HEADER = ["date", "time", "kind", "articles", "cards", "title", "correct"]
LOG_RUN = "run"    # 브리프를 한 번 만든 기록
LOG_QUIZ = "quiz"  # 퀴즈 한 문제를 채점한 기록

KST = timezone(timedelta(hours=9))


def _read_seen_file() -> list[str]:
    """seen.json 을 읽는다. 파일이 없거나 깨졌으면 빈 목록."""
    try:
        with SEEN_PATH.open(encoding="utf-8") as fp:
            raw = json.load(fp)
    except (OSError, ValueError):
        return []
    if not isinstance(raw, list):
        return []
    return [str(title).strip() for title in raw if str(title).strip()]


def _write_seen_file(titles: list[str]) -> None:
    """seen.json 을 쓴다. 실패해도 이번 브리프는 그대로 보여 준다."""
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with SEEN_PATH.open("w", encoding="utf-8") as fp:
            json.dump(titles, fp, ensure_ascii=False, indent=1)
    except OSError:
        pass


def load_seen() -> list[str]:
    """지난번 브리프에서 다룬 이야기 제목(최근 것이 앞)."""
    return _read_seen_file()


def add_seen(titles: list[str], keep: int = MAX_SEEN) -> None:
    """이번에 다룬 이야기 제목을 앞에 붙이고 최근 keep 개만 남긴다."""
    merged: list[str] = []
    for title in [*titles, *load_seen()]:  # 새 제목을 먼저 넣어 최근 순서를 유지한다
        cleaned = str(title).strip()
        if cleaned and cleaned not in merged:
            merged.append(cleaned)
    _write_seen_file(merged[:keep])


def clear_seen() -> None:
    """기록을 모두 지운다(사이드바의 '지난 기록 지우기')."""
    try:
        SEEN_PATH.unlink()
    except OSError:
        pass


def _empty_feedback() -> dict[str, list[str]]:
    """빈 피드백 사전({like: [], dislike: []})을 새로 만든다."""
    return {kind: [] for kind in FEEDBACK_KINDS}


def load_feedback() -> dict[str, list[str]]:
    """👍/👎 로 표시한 이야기 제목을 읽는다. 파일이 없거나 깨졌으면 빈 목록."""
    feedback = _empty_feedback()
    try:
        with FEEDBACK_PATH.open(encoding="utf-8") as fp:
            raw = json.load(fp)
    except (OSError, ValueError):
        return feedback
    if not isinstance(raw, dict):
        return feedback
    for kind in FEEDBACK_KINDS:
        values = raw.get(kind)
        if isinstance(values, list):
            feedback[kind] = [str(title).strip() for title in values if str(title).strip()]
    return feedback


def _write_feedback_file(feedback: dict[str, list[str]]) -> None:
    """feedback.json 을 쓴다. 실패해도 이번 브리프는 그대로 보여 준다."""
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with FEEDBACK_PATH.open("w", encoding="utf-8") as fp:
            json.dump(feedback, fp, ensure_ascii=False, indent=1)
    except OSError:
        pass


def add_feedback(title: str, kind: str, keep: int = MAX_FEEDBACK) -> None:
    """카드의 👍('like')/👎('dislike')를 저장한다.

    - 같은 제목이 이미 있으면 맨 앞으로 올린다(중복 저장하지 않음).
    - 반대쪽 목록에서는 지운다(싫어하던 이야기를 좋아하게 바뀔 수 있으므로).
    - 모르는 kind 는 조용히 무시한다(오타·구버전 호출로 앱이 죽지 않도록).
    """
    cleaned_kind = str(kind).strip()
    cleaned_title = str(title).strip()
    if cleaned_kind not in FEEDBACK_KINDS or not cleaned_title:
        return

    feedback = load_feedback()
    for other in FEEDBACK_KINDS:
        feedback[other] = [value for value in feedback[other] if value != cleaned_title]
    feedback[cleaned_kind] = [cleaned_title, *feedback[cleaned_kind]][:keep]
    _write_feedback_file(feedback)


def clear_feedback() -> None:
    """👍/👎 기록을 모두 지운다(사이드바의 '👎 목록 지우기')."""
    try:
        FEEDBACK_PATH.unlink()
    except OSError:
        pass


# ---------------------------------------------------------------- 학습 기록 (data/log.csv)


def _now(now: datetime | None = None) -> datetime:
    """기록에 남길 시각(한국 시간). 테스트에서 원하는 시각을 넣을 수 있다."""
    moment = now or datetime.now(KST)
    if moment.tzinfo is None:
        return moment.replace(tzinfo=KST)
    return moment.astimezone(KST)


def _append_log(row: dict[str, object]) -> None:
    """log.csv 에 한 줄 추가한다(파일이 없으면 머리글부터 쓴다). 실패해도 조용히 넘어간다."""
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        need_header = not LOG_PATH.exists() or LOG_PATH.stat().st_size == 0
        with LOG_PATH.open("a", encoding="utf-8", newline="") as fp:
            writer = csv.DictWriter(fp, fieldnames=LOG_HEADER)
            if need_header:
                writer.writeheader()
            writer.writerow({key: row.get(key, "") for key in LOG_HEADER})
    except OSError:
        pass


def log_run(articles: int, cards: int, now: datetime | None = None) -> None:
    """브리프를 한 번 만든 기록을 남긴다(연속일수 계산에 쓰인다)."""
    moment = _now(now)
    try:
        counts: dict[str, object] = {"articles": int(articles), "cards": int(cards)}
    except (TypeError, ValueError):
        counts = {"articles": "", "cards": ""}
    _append_log(
        {
            "date": moment.strftime("%Y-%m-%d"),
            "time": moment.strftime("%H:%M:%S"),
            "kind": LOG_RUN,
            **counts,
        }
    )


def log_quiz(correct: bool, title: str = "", now: datetime | None = None) -> None:
    """퀴즈 한 문제를 채점한 기록을 남긴다(정답률 계산에 쓰인다)."""
    moment = _now(now)
    _append_log(
        {
            "date": moment.strftime("%Y-%m-%d"),
            "time": moment.strftime("%H:%M:%S"),
            "kind": LOG_QUIZ,
            "title": str(title).strip()[:80],  # 제목이 길어도 CSV 가 깨지지 않게 자른다
            "correct": 1 if correct else 0,
        }
    )


def load_log() -> list[dict[str, str]]:
    """log.csv 의 모든 줄을 읽는다. 파일이 없거나 깨졌으면 빈 목록."""
    try:
        with LOG_PATH.open(encoding="utf-8", newline="") as fp:
            rows = list(csv.DictReader(fp))
    except (OSError, ValueError, csv.Error):
        return []
    return [
        row
        for row in rows
        if isinstance(row, dict) and (row.get("date") or "").strip()
    ]


def summary(today: date | None = None) -> dict[str, int]:
    """'연속 며칠째 · 용어 정답률'을 계산한다.

    - days     : 기록이 있는 날짜를 하루 단위로 이어 센 일수. 가장 최근 기록이 오늘보다
                 이틀 이상 전이면 0(연속이 끊긴 것으로 본다).
    - quiz_total / quiz_correct : 푼 문제 수와 그중 맞힌 수.
    - accuracy : 정답률(%). 푼 문제가 없으면 0.

    기록이 없으면 전부 0 이며, 이때도 오류 없이 동작한다.
    """
    rows = load_log()
    dates: set[date] = set()
    quiz_total = 0
    quiz_correct = 0

    for row in rows:
        try:
            dates.add(datetime.strptime(str(row.get("date", "")).strip(), "%Y-%m-%d").date())
        except ValueError:
            continue
        if str(row.get("kind", "")).strip() != LOG_QUIZ:
            continue
        quiz_total += 1
        if str(row.get("correct", "")).strip() in ("1", "true", "True"):
            quiz_correct += 1

    days = 0
    ordered = sorted(dates)
    base = today or _now().date()
    if ordered and 0 <= (base - ordered[-1]).days <= 1:
        days = 1
        # 가장 최근 날짜부터 거꾸로 보며 하루씩 이어진 날을 센다.
        for earlier, later in zip(reversed(ordered[:-1]), reversed(ordered[1:])):
            if (later - earlier).days == 1:
                days += 1
            else:
                break

    accuracy = round(quiz_correct / quiz_total * 100) if quiz_total else 0
    return {
        "days": days,
        "quiz_total": quiz_total,
        "quiz_correct": quiz_correct,
        "accuracy": accuracy,
    }


def clear_log() -> None:
    """학습 기록을 모두 지운다(사이드바의 '학습 기록 지우기')."""
    try:
        LOG_PATH.unlink()
    except OSError:
        pass