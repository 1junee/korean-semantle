"""단어 목록과 벡터. 유사도·순위 계산."""

from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path
from typing import Sequence

import numpy as np

# backend/app/words.py -> 저장소 루트/data
DATA = Path(__file__).resolve().parents[2] / "data"

# 같은 벡터끼리 비교할 때 부동소수 오차로 순위가 흔들리지 않게 한다
EPS = 1e-9


@dataclass(frozen=True)
class Vocab:
    words: list[str]  # words.txt 순서
    index: dict[str, int]
    matrix: np.ndarray  # (단어 수, 차원), 행마다 단위 벡터

    def __contains__(self, word: str) -> bool:
        return word in self.index

    def __len__(self) -> int:
        return len(self.words)

    def vector(self, word: str) -> np.ndarray:
        return self.matrix[self.index[word]]


@lru_cache(maxsize=1)
def load_vocab() -> Vocab:
    words = (DATA / "words.txt").read_text(encoding="utf-8").split()
    with open(DATA / "word_vectors.json", encoding="utf-8") as f:
        rows = json.load(f)
    by_word = {row["word"]: row["embedding"] for row in rows}
    matrix = np.asarray([by_word[w] for w in words], dtype=np.float64)
    matrix /= np.linalg.norm(matrix, axis=1, keepdims=True)
    return Vocab(words=words, index={w: i for i, w in enumerate(words)}, matrix=matrix)


def unit(v: Sequence[float]) -> np.ndarray:
    v = np.asarray(v, dtype=np.float64)
    return v / np.linalg.norm(v)


def to_score(sim: float) -> float:
    """코사인 유사도 × 100, 소수 둘째 자리."""
    return round(float(sim) * 100, 2)


class Target:
    """정답 하나에 대한 목록 단어들의 유사도."""

    def __init__(self, vocab: Vocab, answer: str):
        self.vocab = vocab
        self.answer = answer
        self.vector = vocab.vector(answer)
        self.sims = vocab.matrix @ self.vector  # 목록 단어마다 정답과의 유사도
        self.order = np.argsort(-self.sims, kind="stable")  # 가까운 순

    def similarity(self, v: np.ndarray) -> float:
        return float(v @ self.vector)

    def rank(self, sim: float) -> int:
        """목록 단어 중 나보다 정답에 가까운 단어 수 + 1. 정답도 센다."""
        return int(np.count_nonzero(self.sims > sim + EPS)) + 1

    def nearest(self, n: int) -> list[tuple[str, float, int]]:
        """정답을 뺀 가까운 단어 n개: (단어, 유사도, 순위). 순위는 2부터."""
        out = []
        for i in self.order:
            word = self.vocab.words[i]
            if word == self.answer:
                continue
            out.append((word, float(self.sims[i]), len(out) + 2))
            if len(out) == n:
                break
        return out
