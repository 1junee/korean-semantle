"""게임 주소: 상태, 추측, 포기, 새 게임."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ..deps import get_game
from ..game import Game

router = APIRouter(prefix="/api", tags=["game"])

GameDep = Annotated[Game, Depends(get_game)]


class GuessIn(BaseModel):
    word: str


@router.get("/game")
def get_state(game: GameDep):
    return game.state()


@router.post("/guess")
def post_guess(body: GuessIn, game: GameDep):
    return game.guess(body.word)


@router.post("/give-up")
def post_give_up(game: GameDep):
    return game.give_up()


@router.post("/new-game")
def post_new_game(game: GameDep):
    return game.new_game()
