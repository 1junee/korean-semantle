# Korean Semantle — 백엔드

FastAPI 서버. 숨겨 둔 정답과 추측한 단어의 유사도·순위를 계산한다. 주소는 모두 `/api/`로 시작한다.
동작의 기준은 [`spec/semantle.md`](../spec/semantle.md)다.

아래 명령은 모두 **저장소 루트**(`korean-semantle/`)에서 실행한다.

## 1. 준비물

- [uv](https://docs.astral.sh/uv/) — 파이썬과 의존성을 관리한다
- Python 3.12 이상 (없으면 uv가 받아 준다)
- Voyage API 키 — 목록에 없는 단어를 임베딩할 때 쓴다
- Anthropic API 키 — 힌트를 만들 때 쓴다 (힌트 기능부터)

## 2. 의존성 설치

```bash
uv --directory backend sync
```

`backend/.venv`가 만들어지고 `pyproject.toml`·`uv.lock`에 적힌 패키지가 설치된다.

| 패키지 | 쓰는 곳 |
| --- | --- |
| fastapi[standard] | 서버. `fastapi dev` 명령(fastapi-cli)과 uvicorn이 같이 들어온다 |
| numpy | 유사도·순위 계산 |
| kiwipiepy | 명사·조사 판별 (입력 검사) |
| voyageai | 목록에 없는 단어 임베딩 |
| anthropic | 힌트 (힌트 기능부터) |
| pytest, httpx (dev) | 테스트 |

## 3. API 키 넣기

```bash
cp backend/.env.example backend/.env
```

`backend/.env`를 열어 키를 채운다.

```
ANTHROPIC_API_KEY=...
VOYAGE_API_KEY=...
```

- `.env`는 `.gitignore`에 들어 있어 커밋되지 않는다. 키를 코드나 로그에 넣지 않는다.
- 서버는 키를 **환경 변수**로만 읽는다. `.env`를 직접 읽지 않으므로, 실행할 때 `--env-file .env`로 넘겨 준다 (아래 4번).

## 4. 서버 켜기

```bash
uv --directory backend run --env-file .env fastapi dev app/main.py
```

- 주소: http://localhost:8000 (화면의 Vite 서버가 `/api`를 여기로 넘긴다)
- 주소 목록과 직접 호출해 보기: http://localhost:8000/docs
- `fastapi dev`: 개발용. 코드를 고치면 서버가 저절로 다시 켜진다
- 배포처럼 자동 재시작 없이 켜려면 `fastapi run app/main.py`
- uvicorn으로 직접 켜도 같다: `uv --directory backend run --env-file .env uvicorn app.main:app --reload`
- `--env-file .env`를 빼면 Voyage 키가 없어서 목록에 없는 단어가 모두 `EMBED_FAILED`가 된다

켜질 때 `data/word_vectors.json`(26MB)을 한 번 읽어 메모리에 올린다. 게임 상태도 메모리에만 있으므로 **서버를 끄면 게임이 사라진다**.

## 5. 직접 불러 보기

```bash
curl localhost:8000/api/game                                   # 지금 게임 상태
curl -X POST localhost:8000/api/guess \
     -H 'Content-Type: application/json' -d '{"word": "하늘"}'  # 추측
curl -X POST localhost:8000/api/give-up                        # 포기 (정답과 가까운 단어 10개)
curl -X POST localhost:8000/api/new-game                       # 새 게임 (끝난 게임에서만)
```

| 메서드 | 주소 | 하는 일 |
| --- | --- | --- |
| GET | `/api/game` | 지금 게임 상태 (새로고침 때 부른다) |
| POST | `/api/guess` | 단어 하나 추측 → 유사도·순위 |
| POST | `/api/give-up` | 포기 → 정답과 가까운 단어 10개 |
| POST | `/api/new-game` | 그날의 다음 정답으로 새 게임 (하루 5게임) |
| POST | `/api/hint` | 힌트 (아직 없음) |

실패하면 `{"code": "...", "message": "..."}`가 돌아온다. 코드 목록은 스펙의 "막을 것"과 `app/errors.py`에 있다.

## 6. 테스트

```bash
uv --directory backend run pytest                                  # 전체 (실제 Voyage 테스트는 건너뜀)
uv --directory backend run --env-file .env pytest -m voyage -v     # 실제 Voyage를 부르는 테스트만
```

- 테스트는 Voyage·Claude를 실제로 부르지 않는다. `tests/conftest.py`의 가짜(`FakeEmbed`, `Clock`, `fixed_answers`)를 `create_app`에 넣는다.
- `-m voyage` 테스트만 진짜 Voyage를 부른다. 키가 없으면 저절로 건너뛴다.

## 7. 코드 구조

```
backend/app/
  main.py            create_app: 벡터를 읽고, 게임 객체를 app.state.game에 넣고, 라우터를 붙인다
  deps.py            get_game: 요청에서 게임 객체를 꺼낸다 (라우터가 Depends로 받는다)
  routers/game.py    /api/game, /api/guess, /api/give-up, /api/new-game
  game.py            게임 규칙: 정답 고르기(날짜 시드), 추측, 포기, 새 게임, 한국 시간 날짜
  words.py           단어 목록·벡터 불러오기, 유사도와 순위 계산
  validation.py      입력 검사 ("막을 것" 표 1~6번, kiwipiepy)
  errors.py          오류 코드 → 메시지·상태 코드
```

요청 하나가 지나가는 길:

```
POST /api/guess {"word": "하늘"}
  → routers/game.py      주소를 받고
  → deps.py              게임 객체를 꺼내서
  → game.py  Game.guess  끝난 게임인지 보고
      → validation.py    공백 떼기, 1~6번 검사
      →                  중복 검사 (7번)
      → words.py         목록 단어면 저장된 벡터, 아니면 Voyage로 임베딩
                         → 유사도 × 100, 순위 = 나보다 가까운 목록 단어 수 + 1
  ← {"guess": {...}, "correct": false, "attempts": 1}

실패하면 GameError("코드") → main.py의 처리 함수가 400/502 {code, message}로 바꾼다
```

### 테스트에서 바꿔 끼우는 것

`create_app(embed=..., now=..., answers=...)`

| 인자 | 실제 서버 (기본값) | 테스트 |
| --- | --- | --- |
| `embed` | Voyage `voyage-4-lite`, `input_type='document'` | `FakeEmbed` (정해 둔 벡터만 돌려주고 나머지는 실패) |
| `now` | 지금 UTC 시각 | `Clock` (시각을 마음대로 바꿈) |
| `answers` | 한국 날짜를 시드로 목록에서 5개 무작위 | `fixed_answers` (정답을 정해 둠) |
