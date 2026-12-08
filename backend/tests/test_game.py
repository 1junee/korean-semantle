"""GET /api/game, POST /api/give-up, POST /api/new-game — 게임 상태와 정답 정하기.

스펙: 정한 것 > 정답은 언제 정하나 · 게임이 끝나는 때,
      확인할 것 > 추측 (서버), 주소와 응답
"""

from datetime import date, datetime, timedelta, timezone

from fastapi.testclient import TestClient

from conftest import DAY, KST, Clock, FakeEmbed, fixed_answers

UTC = timezone.utc

STATE_KEYS = {
    "date", "game_no", "games_per_day", "status", "guesses", "last_guess",
    "hints", "hints_left", "answer", "nearest",
}


def guess(client, word):
    return client.post("/api/guess", json={"word": word})


def finish(client):
    """지금 게임을 포기해서 끝내고, 끝난 상태를 돌려준다."""
    r = client.post("/api/give-up")
    assert r.status_code == 200
    return r.json()


def recording_answers(per_day):
    """answers 가짜. 날짜마다 다른 5개를 돌려주고, 받은 날짜를 남긴다."""
    calls = []

    def answers(d):
        calls.append(d)
        return list(per_day[d])

    answers.calls = calls
    return answers


# --- GET /api/game -----------------------------------------------------------


def test_initial_state(client):
    r = client.get("/api/game")
    assert r.status_code == 200
    assert r.json() == {
        "date": "2026-12-08",
        "game_no": 1,
        "games_per_day": 5,
        "status": "playing",
        "guesses": [],
        "last_guess": None,
        "hints": [],
        "hints_left": 3,
        "answer": None,
        "nearest": None,
    }


def test_guesses_sorted_by_similarity_and_last_guess(client):
    guess(client, "컴퓨터")
    guess(client, "하늘")
    guess(client, "물고기")
    state = client.get("/api/game").json()

    sims = [g["similarity"] for g in state["guesses"]]
    assert sims == sorted(sims, reverse=True)
    assert [g["word"] for g in state["guesses"]] == ["하늘", "물고기", "컴퓨터"]
    assert state["last_guess"]["word"] == "물고기"
    assert state["last_guess"]["no"] == 3


def test_answer_hidden_while_playing(client):
    guess(client, "하늘")
    state = client.get("/api/game").json()
    assert state["answer"] is None
    assert "바다" not in str(state)


def test_state_after_solved(client):
    guess(client, "하늘")
    guess(client, "바다")
    state = client.get("/api/game").json()
    assert state["status"] == "solved"
    assert state["answer"] == "바다"
    assert state["nearest"] is None
    assert state["guesses"][0]["word"] == "바다"
    assert state["guesses"][0]["rank"] == 1


def test_state_survives_reload(client):
    # 새로고침 = 같은 서버에 GET을 다시 부른다
    guess(client, "하늘")
    first = client.get("/api/game").json()
    second = client.get("/api/game").json()
    assert first == second
    assert len(second["guesses"]) == 1


# --- 정답 정하기 -------------------------------------------------------------


def test_server_starts_with_first_answer_of_the_day(make_client):
    client = make_client(answers=fixed_answers("하늘", "바다"))
    assert finish(client)["answer"] == "하늘"


def test_default_answers_same_for_same_day(clock):
    from app.main import create_app

    def all_answers_of_day():
        client = TestClient(create_app(embed=FakeEmbed(), now=clock))
        seen = []
        for _ in range(5):
            seen.append(finish(client)["answer"])
            client.post("/api/new-game")
        return seen

    a = all_answers_of_day()
    b = all_answers_of_day()  # 서버를 다시 켠 것과 같다
    assert a == b


def test_default_answers_are_5_distinct_list_words(clock, words):
    from app.main import create_app

    client = TestClient(create_app(embed=FakeEmbed(), now=clock))
    seen = []
    for _ in range(5):
        seen.append(finish(client)["answer"])
        client.post("/api/new-game")
    assert len(set(seen)) == 5
    assert all(w in words for w in seen)


def test_default_answers_differ_by_day():
    from app.main import create_app

    def answers_on(t):
        client = TestClient(create_app(embed=FakeEmbed(), now=Clock(t)))
        seen = []
        for _ in range(5):
            seen.append(finish(client)["answer"])
            client.post("/api/new-game")
        return seen

    day1 = answers_on(datetime(2026, 12, 8, 12, 0, tzinfo=KST))
    day2 = answers_on(datetime(2026, 12, 9, 12, 0, tzinfo=KST))
    assert day1 != day2


def test_date_is_counted_in_korean_time(make_client):
    # UTC 12월 7일 15:01 = 한국 12월 8일 0:01
    answers = recording_answers({DAY: ["바다", "하늘", "물고기", "컴퓨터", "사람"]})
    client = make_client(
        answers=answers,
        now=Clock(datetime(2026, 12, 7, 15, 1, tzinfo=UTC)),
    )
    assert client.get("/api/game").json()["date"] == "2026-12-08"
    assert answers.calls and set(answers.calls) == {DAY}


def test_just_before_korean_midnight_is_previous_day(make_client):
    # UTC 12월 7일 14:59 = 한국 12월 7일 23:59
    prev = date(2026, 12, 7)
    answers = recording_answers({prev: ["바다", "하늘", "물고기", "컴퓨터", "사람"]})
    client = make_client(
        answers=answers,
        now=Clock(datetime(2026, 12, 7, 14, 59, tzinfo=UTC)),
    )
    assert client.get("/api/game").json()["date"] == "2026-12-07"


# --- POST /api/give-up -------------------------------------------------------


def test_give_up_reveals_answer_and_nearest_10(client):
    state = finish(client)
    assert set(state) == STATE_KEYS
    assert state["status"] == "gave_up"
    assert state["answer"] == "바다"

    nearest = state["nearest"]
    assert len(nearest) == 10
    assert [n["rank"] for n in nearest] == list(range(2, 12))
    assert all(n["no"] is None and n["in_list"] is True for n in nearest)
    assert "바다" not in [n["word"] for n in nearest]
    sims = [n["similarity"] for n in nearest]
    assert sims == sorted(sims, reverse=True)


def test_give_up_nearest_matches_data(client):
    # 데이터로 확인한 값 (정답 바다, 2~11위)
    words = [n["word"] for n in finish(client)["nearest"]]
    assert words == [
        "바닷물", "바닷가", "해물", "해안", "물기",
        "강물", "호수", "파도", "하늘", "앞바다",
    ]


def test_give_up_keeps_guesses(client):
    guess(client, "하늘")
    state = finish(client)
    assert [g["word"] for g in state["guesses"]] == ["하늘"]
    assert client.get("/api/game").json() == state


def test_give_up_twice_is_game_over(client):
    finish(client)
    r = client.post("/api/give-up")
    assert r.status_code == 400
    assert r.json()["code"] == "GAME_OVER"


def test_give_up_after_solved_is_game_over(client):
    guess(client, "바다")
    r = client.post("/api/give-up")
    assert r.status_code == 400
    assert r.json()["code"] == "GAME_OVER"


# --- POST /api/new-game ------------------------------------------------------


def test_new_game_while_playing_is_not_finished(client):
    guess(client, "하늘")
    r = client.post("/api/new-game")
    assert r.status_code == 400
    assert r.json() == {
        "code": "NOT_FINISHED",
        "message": "먼저 정답을 맞히거나 포기해 주세요",
    }
    state = client.get("/api/game").json()
    assert state["game_no"] == 1
    assert len(state["guesses"]) == 1


def test_new_game_after_solved_moves_to_next_answer(make_client):
    client = make_client(answers=fixed_answers("바다", "하늘"))
    guess(client, "바다")
    r = client.post("/api/new-game")
    assert r.status_code == 200
    state = r.json()
    assert set(state) == STATE_KEYS
    assert state["game_no"] == 2
    assert state["status"] == "playing"
    assert state["guesses"] == []
    assert state["last_guess"] is None
    assert state["hints"] == []
    assert state["hints_left"] == 3
    assert state["answer"] is None
    assert finish(client)["answer"] == "하늘"


def test_new_game_after_give_up_moves_to_next_answer(make_client):
    client = make_client(answers=fixed_answers("바다", "하늘"))
    finish(client)
    assert client.post("/api/new-game").json()["game_no"] == 2
    assert finish(client)["answer"] == "하늘"


def test_new_game_clears_duplicate_check(make_client):
    client = make_client(answers=fixed_answers("바다", "물고기"))
    guess(client, "하늘")
    finish(client)
    client.post("/api/new-game")
    assert guess(client, "하늘").status_code == 200


def test_no_more_games_after_fifth(make_client):
    client = make_client(answers=fixed_answers("바다", "하늘", "물고기", "컴퓨터", "사람"))
    for _ in range(4):
        finish(client)
        assert client.post("/api/new-game").status_code == 200
    last = finish(client)
    assert last["game_no"] == 5
    assert last["answer"] == "사람"

    r = client.post("/api/new-game")
    assert r.status_code == 400
    assert r.json() == {"code": "NO_MORE_GAMES", "message": "오늘 게임 끝 이제 좀 쉬세요"}
    state = client.get("/api/game").json()
    assert state["game_no"] == 5
    assert state["answer"] == "사람"


def test_not_finished_is_checked_before_no_more_games(make_client):
    client = make_client()
    for _ in range(4):
        finish(client)
        client.post("/api/new-game")
    # 5번째 게임을 끝내지 않고 누르면 NOT_FINISHED
    assert client.post("/api/new-game").json()["code"] == "NOT_FINISHED"


# --- 날짜가 바뀔 때 ----------------------------------------------------------


def two_day_answers():
    day1, day2 = DAY, DAY + timedelta(days=1)
    return day1, day2, recording_answers({
        day1: ["바다", "하늘", "물고기", "컴퓨터", "사람"],
        day2: ["학교", "사람", "컴퓨터", "물고기", "하늘"],
    })


def test_date_change_keeps_current_game(make_client, clock):
    _, _, answers = two_day_answers()
    client = make_client(answers=answers)
    guess(client, "하늘")
    clock.t += timedelta(days=1)

    state = client.get("/api/game").json()
    assert state["date"] == "2026-12-08"
    assert state["game_no"] == 1
    assert len(state["guesses"]) == 1
    assert guess(client, "바다").json()["correct"] is True


def test_new_game_after_date_change_starts_first_answer_of_today(make_client, clock):
    _, _, answers = two_day_answers()
    client = make_client(answers=answers)
    finish(client)
    client.post("/api/new-game")  # 12/8의 2번째 게임
    finish(client)
    clock.t += timedelta(days=1)

    state = client.post("/api/new-game").json()
    assert state["date"] == "2026-12-09"
    assert state["game_no"] == 1
    assert finish(client)["answer"] == "학교"


def test_date_change_skips_no_more_games(make_client, clock):
    _, _, answers = two_day_answers()
    client = make_client(answers=answers)
    for _ in range(4):
        finish(client)
        client.post("/api/new-game")
    finish(client)
    clock.t += timedelta(days=1)

    r = client.post("/api/new-game")
    assert r.status_code == 200
    assert r.json()["date"] == "2026-12-09"
    assert r.json()["game_no"] == 1


def test_date_change_still_requires_finishing(make_client, clock):
    _, _, answers = two_day_answers()
    client = make_client(answers=answers)
    clock.t += timedelta(days=1)
    assert client.post("/api/new-game").json()["code"] == "NOT_FINISHED"
