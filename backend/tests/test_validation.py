"""POST /api/guess — 막을 것.

스펙: 막을 것 (입력 표, 게임 상태 표)
"""

import pytest

from conftest import FakeEmbed


def guess(client, word):
    return client.post("/api/guess", json={"word": word})


MESSAGES = {
    "EMPTY": "단어를 입력해 주세요",
    "HAS_SPACE": "띄어쓰기 없이 한 단어만 입력해 주세요",
    "NOT_HANGUL": "한글로만 입력해 주세요",
    "JAMO": "자음이나 모음만 따로 쓸 수 없어요",
    "HAS_PARTICLE": "조사 없이 명사만 입력해 주세요",
    "NOT_NOUN": "명사만 입력할 수 있어요",
    "DUPLICATE": "이미 입력한 단어예요",
    "GAME_OVER": "이 게임은 끝났어요. 새 게임을 눌러 주세요",
}


def assert_blocked(r, code):
    assert r.status_code == 400
    assert r.json() == {"code": code, "message": MESSAGES[code]}


# --- 표의 예마다 ------------------------------------------------------------


@pytest.mark.parametrize(
    "word, code",
    [
        ("", "EMPTY"),
        ("  ", "EMPTY"),
        ("푸른 바다", "HAS_SPACE"),
        ("sea", "NOT_HANGUL"),
        ("바다1", "NOT_HANGUL"),
        ("바다!", "NOT_HANGUL"),
        ("ㅋㅋㅋ", "JAMO"),
        ("바닿ㅏ", "JAMO"),
        ("바다가", "HAS_PARTICLE"),
        ("바다를", "HAS_PARTICLE"),
        ("먹다", "NOT_NOUN"),
        ("빨리", "NOT_NOUN"),
        ("행복한", "NOT_NOUN"),
    ],
)
def test_blocked_input(client, word, code):
    assert_blocked(guess(client, word), code)


@pytest.mark.parametrize(
    "word",
    ["", "푸른 바다", "sea", "ㅋㅋㅋ", "바다가", "먹다"],
)
def test_blocked_input_is_not_recorded_or_embedded(make_client, word):
    embed = FakeEmbed()
    client = make_client(embed=embed)
    guess(client, word)

    assert embed.calls == []
    state = client.get("/api/game").json()
    assert state["guesses"] == []
    assert state["last_guess"] is None
    assert guess(client, "하늘").json()["guess"]["no"] == 1


# --- 검사 순서: 위에 있는 규칙 하나만 -----------------------------------------


@pytest.mark.parametrize(
    "word, code",
    [
        ("ㅋㅋ 1", "HAS_SPACE"),  # 2·3·4 모두 걸림 → 2
        ("바다ㅋ!", "NOT_HANGUL"),  # 3·4 모두 걸림 → 3
        ("sea가", "NOT_HANGUL"),  # 3·5 → 3
    ],
)
def test_first_matching_rule_wins(client, word, code):
    assert_blocked(guess(client, word), code)


def test_duplicate_is_checked_last(client):
    guess(client, "하늘")
    # 이미 넣은 단어라도 띄어쓰기가 있으면 HAS_SPACE가 먼저
    assert_blocked(guess(client, "하 늘"), "HAS_SPACE")


# --- 앞뒤 공백 ---------------------------------------------------------------


def test_surrounding_spaces_are_trimmed(client):
    body = guess(client, " 하늘 ").json()
    assert body["guess"]["word"] == "하늘"
    assert body["guess"]["in_list"] is True


def test_trimmed_answer_is_correct(client):
    assert guess(client, "  바다\t").json()["correct"] is True


# --- 명사 판별 ---------------------------------------------------------------


@pytest.mark.parametrize("word", ["사막", "레일바이크", "유튜브"])
def test_out_of_list_nouns_are_accepted(make_client, vectors, word):
    client = make_client(embed=FakeEmbed({word: vectors["하늘"]}))
    r = guess(client, word)
    assert r.status_code == 200
    assert r.json()["guess"]["in_list"] is False


def test_list_words_skip_noun_check(client):
    # '가까이'는 목록에 있다. 목록 단어는 5·6을 검사하지 않는다
    r = guess(client, "가까이")
    assert r.status_code == 200
    assert r.json()["guess"]["in_list"] is True


# --- 같은 단어 두 번 ---------------------------------------------------------


def test_duplicate(client):
    guess(client, "하늘")
    assert_blocked(guess(client, "하늘"), "DUPLICATE")


def test_duplicate_with_surrounding_spaces(client):
    guess(client, "하늘")
    assert_blocked(guess(client, "  하늘 "), "DUPLICATE")


def test_duplicate_out_of_list_word_is_not_embedded_again(make_client, vectors):
    embed = FakeEmbed({"사막": vectors["하늘"]})
    client = make_client(embed=embed)
    guess(client, "사막")
    assert_blocked(guess(client, "사막"), "DUPLICATE")
    assert embed.calls == ["사막"]


def test_duplicate_does_not_count(client):
    guess(client, "하늘")
    guess(client, "하늘")
    assert guess(client, "물고기").json()["attempts"] == 2


# --- 끝난 게임 ---------------------------------------------------------------


def test_guess_after_solved_is_game_over(client):
    guess(client, "바다")
    assert_blocked(guess(client, "하늘"), "GAME_OVER")


def test_guess_after_give_up_is_game_over(client):
    client.post("/api/give-up")
    assert_blocked(guess(client, "하늘"), "GAME_OVER")
