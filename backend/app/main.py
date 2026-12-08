"""FastAPI 서버. 주소는 모두 /api/로 시작한다 (app/routers/)."""

from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .errors import GameError
from .game import Answers, Embed, Game, Now, seeded_answers
from .routers import game as game_router
from .words import load_vocab

VOYAGE_MODEL = "voyage-4-lite"


def voyage_embed() -> Embed:
    """목록에 없는 단어를 Voyage로 임베딩한다. 파일과 맞추려고 input_type='document'."""
    client = None

    def embed(word: str):
        nonlocal client
        if client is None:
            import voyageai

            client = voyageai.Client()  # VOYAGE_API_KEY 환경 변수를 읽는다
        result = client.embed([word], model=VOYAGE_MODEL, input_type="document")
        return result.embeddings[0]

    return embed


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


async def on_game_error(_request: Request, exc: GameError) -> JSONResponse:
    return JSONResponse(status_code=exc.status, content=exc.body())


def create_app(*, embed: Embed | None = None, now: Now | None = None, answers: Answers | None = None) -> FastAPI:
    """앱을 만든다. 테스트는 embed·now·answers에 가짜를 넣고, 실제 서버는 기본값을 쓴다."""
    vocab = load_vocab()

    app = FastAPI(title="Korean Semantle")
    app.state.game = Game(
        vocab=vocab,
        embed=embed or voyage_embed(),
        now=now or utc_now,
        answers=answers or seeded_answers(vocab),
    )
    app.add_exception_handler(GameError, on_game_error)
    app.include_router(game_router.router)
    return app


app = create_app()
