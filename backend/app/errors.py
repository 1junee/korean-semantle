"""실패 응답: {"code", "message"}. 코드와 메시지는 스펙의 '막을 것'을 따른다."""

MESSAGES = {
    "EMPTY": "단어를 입력해 주세요",
    "HAS_SPACE": "띄어쓰기 없이 한 단어만 입력해 주세요",
    "NOT_HANGUL": "한글로만 입력해 주세요",
    "JAMO": "자음이나 모음만 따로 쓸 수 없어요",
    "HAS_PARTICLE": "조사 없이 명사만 입력해 주세요",
    "NOT_NOUN": "명사만 입력할 수 있어요",
    "DUPLICATE": "이미 입력한 단어예요",
    "GAME_OVER": "이 게임은 끝났어요. 새 게임을 눌러 주세요",
    "HINT_LIMIT": "힌트를 모두 썼어요",
    "NOT_FINISHED": "먼저 정답을 맞히거나 포기해 주세요",
    "NO_MORE_GAMES": "오늘 게임 끝 이제 좀 쉬세요",
    "EMBED_FAILED": "잠시 후 다시 해 주세요",
    "HINT_FAILED": "잠시 후 다시 해 주세요",
}

STATUS = {"EMBED_FAILED": 502, "HINT_FAILED": 502}


class GameError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code
        self.status = STATUS.get(code, 400)

    def body(self) -> dict:
        return {"code": self.code, "message": MESSAGES[self.code]}
