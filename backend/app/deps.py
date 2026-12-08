"""라우터가 쓰는 의존성."""

from fastapi import Request

from .game import Game


def get_game(request: Request) -> Game:
    """create_app이 앱마다 만든 게임 객체."""
    return request.app.state.game
