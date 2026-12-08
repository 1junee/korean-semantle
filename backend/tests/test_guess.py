"""POST /api/guess — 유사도와 순위.

스펙: 확인할 것 > 추측 (서버), 주소와 응답 > POST /api/guess
"""

import os

import pytest

from conftest import FakeEmbed, fixed_answers

TOTAL = 3035


def guess(client, word):
    return client.post("/api/guess", json={"word": word})


# --- 응답 모양 ---------------------------------------------------------------


def test_guess_response_shape(client):
    r = guess(client, "하늘")
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"guess", "correct", "attempts"}
    assert set(body["guess"]) == {"no", "word", "similarity", "rank", "in_list"}
    assert body["guess"]["no"] == 1
    assert body["guess"]["word"] == "하늘"
    assert body["guess"]["in_list"] is True
    assert body["correct"] is False
    assert body["attempts"] == 1


def test_similarity_is_cosine_times_100_rounded_to_2(client, vectors):
    expected = round(float(vectors["하늘"] @ vectors["바다"]) * 100, 2)
    sim = guess(client, "하늘").json()["guess"]["similarity"]
    assert sim == pytest.approx(expected, abs=0.005)
    assert round(sim, 2) == sim


def test_no_and_attempts_count_up(client):
    assert guess(client, "하늘").json()["attempts"] == 1
    body = guess(client, "물고기").json()
    assert body["guess"]["no"] == 2
    assert body["attempts"] == 2


# --- 순위: 목록에 있는 단어 -------------------------------------------------


def test_near_words_rank_within_100_far_word_beyond_1000(client):
    assert guess(client, "하늘").json()["guess"]["rank"] <= 100
    assert guess(client, "물고기").json()["guess"]["rank"] <= 100
    assert guess(client, "컴퓨터").json()["guess"]["rank"] > 1000


def test_list_word_rank_matches_data(client):
    # 데이터로 확인한 값 (정답 바다): 하늘 10위, 물고기 17위, 컴퓨터 1,413위
    assert guess(client, "하늘").json()["guess"]["rank"] == 10
    assert guess(client, "물고기").json()["guess"]["rank"] == 17
    assert guess(client, "컴퓨터").json()["guess"]["rank"] == 1413


def test_answer_gives_100_rank_1_correct(client):
    body = guess(client, "바다").json()
    assert body["guess"]["similarity"] == 100.0
    assert body["guess"]["rank"] == 1
    assert body["correct"] is True


def test_list_word_rank_between_2_and_total(client, vectors):
    # 정답과 가장 먼 목록 단어도 3,035위를 넘지 않는다
    sims = {w: float(v @ vectors["바다"]) for w, v in vectors.items()}
    farthest = min(sims, key=sims.get)
    closest = max((w for w in sims if w != "바다"), key=sims.get)
    assert guess(client, farthest).json()["guess"]["rank"] == TOTAL
    assert guess(client, closest).json()["guess"]["rank"] == 2


# --- 순위: 목록에 없는 단어 -------------------------------------------------


def test_out_of_list_word_is_embedded_and_marked(make_client, vectors):
    embed = FakeEmbed({"사막": vectors["하늘"]})
    client = make_client(embed=embed)
    body = guess(client, "사막").json()
    assert embed.calls == ["사막"]
    assert body["guess"]["word"] == "사막"
    assert body["guess"]["in_list"] is False


def test_list_word_is_not_embedded(make_client):
    embed = FakeEmbed()
    client = make_client(embed=embed)
    guess(client, "하늘")
    assert embed.calls == []


def test_out_of_list_rank_is_closer_list_words_plus_1(make_client, vectors):
    # 하늘과 똑같은 벡터면, 나보다 가까운 목록 단어 수 + 1 = 하늘의 순위(10)
    client = make_client(embed=FakeEmbed({"사막": vectors["하늘"]}))
    body = guess(client, "사막").json()
    assert body["guess"]["rank"] == 10
    expected = round(float(vectors["하늘"] @ vectors["바다"]) * 100, 2)
    assert body["guess"]["similarity"] == pytest.approx(expected, abs=0.005)


def test_out_of_list_rank_can_be_1(make_client, vectors):
    # 정답과 같은 벡터면 더 가까운 목록 단어가 없으니 1위. 정답은 아니다
    client = make_client(embed=FakeEmbed({"사막": vectors["바다"]}))
    body = guess(client, "사막").json()
    assert body["guess"]["rank"] == 1
    assert body["correct"] is False


def test_out_of_list_rank_can_be_total_plus_1(make_client, vectors):
    # 정답과 반대 방향이면 목록 단어 전부가 더 가까우니 3,036위
    client = make_client(embed=FakeEmbed({"사막": -vectors["바다"]}))
    assert guess(client, "사막").json()["guess"]["rank"] == TOTAL + 1


# --- 실제 Voyage (서버를 만든 뒤 확인) --------------------------------------


@pytest.mark.voyage
@pytest.mark.skipif(not os.environ.get("VOYAGE_API_KEY"), reason="VOYAGE_API_KEY 없음")
def test_real_voyage_desert_near_railbike_far():
    from fastapi.testclient import TestClient
    from app.main import create_app

    client = TestClient(create_app(answers=fixed_answers("바다")))
    desert = guess(client, "사막").json()["guess"]
    railbike = guess(client, "레일바이크").json()["guess"]
    assert desert["in_list"] is False and railbike["in_list"] is False
    assert desert["rank"] <= 100
    assert railbike["rank"] > 1000


# --- Voyage 실패 -------------------------------------------------------------


def test_embed_failure_returns_502_and_counts_nothing(make_client):
    client = make_client(embed=FakeEmbed())  # 어떤 단어든 실패
    r = guess(client, "사막")
    assert r.status_code == 502
    assert r.json() == {"code": "EMBED_FAILED", "message": "잠시 후 다시 해 주세요"}

    state = client.get("/api/game").json()
    assert state["guesses"] == []
    assert state["last_guess"] is None
    assert guess(client, "하늘").json()["guess"]["no"] == 1
