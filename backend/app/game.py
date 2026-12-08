"""게임 상태 (메모리). 정답 정하기, 추측, 포기, 새 게임."""

from dataclasses import dataclass, field
from datetime import date, datetime
import random
from typing import Callable, Sequence
from zoneinfo import ZoneInfo

from .errors import GameError
from .validation import clean
from .words import Target, Vocab, to_score, unit

KST = ZoneInfo("Asia/Seoul")
GAMES_PER_DAY = 5
HINTS_PER_GAME = 3
NEAREST_ON_GIVE_UP = 10

Embed = Callable[[str], Sequence[float]]
Now = Callable[[], datetime]
Answers = Callable[[date], list[str]]


def seeded_answers(vocab: Vocab) -> Answers:
    """날짜를 시드로 목록에서 정답 5개를 무작위로 고른다. 같은 날이면 늘 같다."""

    def answers(d: date) -> list[str]:
        return random.Random(d.isoformat()).sample(vocab.words, GAMES_PER_DAY)

    return answers


@dataclass
class Guess:
    no: int
    word: str
    similarity: float
    rank: int
    in_list: bool

    def to_dict(self) -> dict:
        return {
            "no": self.no,
            "word": self.word,
            "similarity": self.similarity,
            "rank": self.rank,
            "in_list": self.in_list,
        }


@dataclass
class Round:
    """게임 한 판."""

    date: date
    game_no: int
    target: Target
    status: str = "playing"  # playing | solved | gave_up
    guesses: list[Guess] = field(default_factory=list)
    hints: list[str] = field(default_factory=list)

    @property
    def finished(self) -> bool:
        return self.status != "playing"


class Game:
    def __init__(self, vocab: Vocab, embed: Embed, now: Now, answers: Answers):
        self.vocab = vocab
        self.embed = embed
        self.now = now
        self.answers = answers
        self.round = self._start(self.today(), 1)

    def today(self) -> date:
        return self.now().astimezone(KST).date()

    def _start(self, d: date, game_no: int) -> Round:
        answer = self.answers(d)[game_no - 1]
        return Round(date=d, game_no=game_no, target=Target(self.vocab, answer))

    # --- 상태 ----------------------------------------------------------------

    def state(self) -> dict:
        r = self.round
        guesses = sorted(r.guesses, key=lambda g: g.similarity, reverse=True)
        nearest = None
        if r.status == "gave_up":
            nearest = [
                {"no": None, "word": w, "similarity": to_score(s), "rank": rank, "in_list": True}
                for w, s, rank in r.target.nearest(NEAREST_ON_GIVE_UP)
            ]
        return {
            "date": r.date.isoformat(),
            "game_no": r.game_no,
            "games_per_day": GAMES_PER_DAY,
            "status": r.status,
            "guesses": [g.to_dict() for g in guesses],
            "last_guess": r.guesses[-1].to_dict() if r.guesses else None,
            "hints": list(r.hints),
            "hints_left": HINTS_PER_GAME - len(r.hints),
            "answer": r.target.answer if r.finished else None,
            "nearest": nearest,
        }

    # --- 추측 ----------------------------------------------------------------

    def guess(self, raw: str) -> dict:
        r = self.round
        if r.finished:
            raise GameError("GAME_OVER")

        word = clean(raw, lambda w: w in self.vocab)
        if any(g.word == word for g in r.guesses):
            raise GameError("DUPLICATE")

        correct = word == r.target.answer
        if correct:
            similarity, rank, in_list = 100.0, 1, True
        else:
            in_list = word in self.vocab
            if in_list:
                vector = self.vocab.vector(word)
            else:
                try:
                    vector = unit(self.embed(word))
                except Exception as e:
                    raise GameError("EMBED_FAILED") from e
            sim = r.target.similarity(vector)
            similarity, rank = to_score(sim), r.target.rank(sim)

        g = Guess(no=len(r.guesses) + 1, word=word, similarity=similarity, rank=rank, in_list=in_list)
        r.guesses.append(g)
        if correct:
            r.status = "solved"
        return {"guess": g.to_dict(), "correct": correct, "attempts": len(r.guesses)}

    # --- 포기 · 새 게임 ------------------------------------------------------

    def give_up(self) -> dict:
        if self.round.finished:
            raise GameError("GAME_OVER")
        self.round.status = "gave_up"
        return self.state()

    def new_game(self) -> dict:
        r = self.round
        if not r.finished:
            raise GameError("NOT_FINISHED")
        today = self.today()
        if today != r.date:
            self.round = self._start(today, 1)
        elif r.game_no >= GAMES_PER_DAY:
            raise GameError("NO_MORE_GAMES")
        else:
            self.round = self._start(today, r.game_no + 1)
        return self.state()
