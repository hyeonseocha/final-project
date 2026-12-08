"""로컬 기록 저장소 (data/ 폴더).

'지난번에 다룬 이야기'를 기억해 두었다가 다음 브리프에서 같은 사건을 다시 고르지 않게 한다.

- 기록 파일은 저장소에 커밋하지 않는다(.gitignore 의 data/).
- 파일이 없거나 깨져 있어도 브리프 표시를 막지 않도록, 모든 입출력은 조용히 실패한다.
  (기록은 '있으면 좋은 것'이지 앱이 동작하기 위한 조건이 아니다.)
"""

from __future__ import annotations

import json
from pathlib import Path

DATA_DIR = Path(__file__).with_name("data")
SEEN_PATH = DATA_DIR / "seen.json"

MAX_SEEN = 60  # 기억할 최근 이야기 제목 개수 (프롬프트가 길어지지 않도록 제한)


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