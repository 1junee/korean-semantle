"""추측(서버) 테스트의 공통 준비.

테스트가 기대하는 서버의 바깥 모양 (구현은 이것만 맞추면 된다):

    from app.main import create_app

    create_app(*, embed=None, now=None, answers=None) -> FastAPI

    - embed:   Callable[[str], Sequence[float]]
               목록에 없는 단어를 임베딩한다. 실패하면 예외를 던진다.
               기본값은 Voyage(voyage-4-lite, input_type='document').
    - now:     Callable[[], datetime]
               시간대가 붙은 지금 시각. 기본값은 datetime.now(timezone.utc).
               서버는 이것을 한국 시간(Asia/Seoul)으로 바꿔 날짜를 센다.
    - answers: Callable[[date], list[str]]
               한국 날짜를 받아 그날의 정답 5개를 순서대로 돌려준다.
               기본값은 날짜를 시드로 단어 목록에서 무작위로 고른다.

게임 상태는 create_app이 만든 앱마다 따로 들고 있다(메모리).
"""

from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

DATA = Path(__file__).resolve().parents[2] / "data"
KST = timezone(timedelta(hours=9))

# 2026-12-08 한국 시간 정오
DEFAULT_NOW = datetime(2026, 12, 8, 12, 0, tzinfo=KST)
DAY = date(2026, 12, 8)


@pytest.fixture(scope="session")
def words():
    return (DATA / "words.txt").read_text(encoding="utf-8").split()


@pytest.fixture(scope="session")
def vectors():
    """단어 -> 단위 벡터. 가짜 임베딩을 만들 때 쓴다."""
    with open(DATA / "word_vectors.json", encoding="utf-8") as f:
        rows = json.load(f)
    out = {}
    for row in rows:
        v = np.asarray(row["embedding"], dtype=np.float64)
        out[row["word"]] = v / np.linalg.norm(v)
    return out


class Clock:
    """테스트에서 시각을 바꿀 수 있는 시계."""

    def __init__(self, t: datetime):
        self.t = t

    def __call__(self) -> datetime:
        return self.t


class FakeEmbed:
    """목록에 없는 단어용 가짜 임베딩.

    table[word]에 벡터가 있으면 돌려주고, 없으면 실패(예외)한다.
    부른 단어를 calls에 남긴다.
    """

    def __init__(self, table=None):
        self.table = dict(table or {})
        self.calls = []

    def __call__(self, word):
        self.calls.append(word)
        if word not in self.table:
            raise RuntimeError(f"fake voyage failure: {word}")
        return list(self.table[word])


def fixed_answers(*per_day):
    """answers 자리에 넣는 가짜. 날짜와 상관없이 같은 5개를 돌려준다."""
    seq = list(per_day) + ["하늘", "물고기", "컴퓨터", "사람", "학교"]
    seq = seq[:5]

    def answers(d):
        return list(seq)

    return answers


@pytest.fixture
def clock():
    return Clock(DEFAULT_NOW)


@pytest.fixture
def make_client(clock):
    """create_app으로 앱을 만들고 TestClient를 돌려준다."""
    from app.main import create_app

    def make(*, embed=None, answers=None, now=None):
        app = create_app(
            embed=embed if embed is not None else FakeEmbed(),
            now=now if now is not None else clock,
            answers=answers if answers is not None else fixed_answers("바다"),
        )
        return TestClient(app)

    return make


@pytest.fixture
def client(make_client):
    """정답이 '바다'인 게임."""
    return make_client()
