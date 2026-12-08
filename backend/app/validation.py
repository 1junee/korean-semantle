"""추측 입력 검사. 스펙 '막을 것' 표의 1~6번 (7번 중복은 게임이 본다)."""

from functools import lru_cache

from kiwipiepy import Kiwi

from .errors import GameError

NOUN_TAGS = {"NNG", "NNP"}


def is_syllable(ch: str) -> bool:
    return "가" <= ch <= "힣"


def is_jamo(ch: str) -> bool:
    # 한글 호환 자모 ㄱ(U+3131) ~ ㅣ(U+3163)
    return "ㄱ" <= ch <= "ㅣ"


@lru_cache(maxsize=1)
def kiwi() -> Kiwi:
    return Kiwi()


def check_noun(word: str) -> None:
    """kiwipiepy 조각이 모두 NNG/NNP면 통과. 명사 뒤에 조사(J*)만 붙으면 HAS_PARTICLE."""
    tags = [t.tag for t in kiwi().tokenize(word)]
    if tags and all(t in NOUN_TAGS for t in tags):
        return
    n = 0
    while n < len(tags) and tags[n] in NOUN_TAGS:
        n += 1
    rest = tags[n:]
    if n > 0 and rest and all(t.startswith("J") for t in rest):
        raise GameError("HAS_PARTICLE")
    raise GameError("NOT_NOUN")


def clean(raw: str, in_list) -> str:
    """앞뒤 공백을 떼고 1~6번을 위에서부터 검사한다. 통과하면 단어를 돌려준다.

    in_list: 단어가 목록에 있는지 알려 주는 함수. 목록 단어는 5·6을 건너뛴다.
    """
    word = raw.strip()
    if not word:
        raise GameError("EMPTY")
    if any(ch.isspace() for ch in word):
        raise GameError("HAS_SPACE")
    if any(not is_syllable(ch) and not is_jamo(ch) for ch in word):
        raise GameError("NOT_HANGUL")
    if any(is_jamo(ch) for ch in word):
        raise GameError("JAMO")
    if not in_list(word):
        check_noun(word)
    return word
