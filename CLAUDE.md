# Korean Semantle

숨겨 둔 한국어 단어를 맞히는 게임. 추측한 단어와 정답의 유사도·순위를 보여 주고, Claude가 힌트를 준다.

무엇을 만들지와 결과가 맞는지는 사용자가 정한다. 동작의 기준은 `spec/semantle.md`다. 스펙에 없거나 애매한 것은 짐작해서 만들지 말고 먼저 묻는다.

## 폴더 구조

```
backend/             uv 프로젝트 (pyproject.toml, .env)
backend/app/         FastAPI 서버 (주소는 모두 /api/로 시작)
backend/tests/       pytest 테스트
frontend/            React + Vite 화면
data/words.txt       단어 3,035개, 한 줄에 하나
data/word_vectors.json  [{"word", "embedding"}] · voyage-4-lite 1024차원 · input_type='document'
spec/semantle.md     스펙 (사용자가 쓰고 고친다)
```

## 실행

```bash
uv --directory backend sync                               # 파이썬 의존성
uv --directory backend run --env-file .env fastapi dev app/main.py  # 서버 :8000 (키는 .env에서 환경 변수로)
npm --prefix frontend install
npm --prefix frontend run dev             # 화면 :5173, /api는 :8000으로 프록시
```

## 테스트

```bash
uv --directory backend run pytest   # 서버
npm --prefix frontend run test   # 화면 (vitest)
```

힌트 테스트는 Claude API를 실제로 부르지 않는다(가짜로 바꿔 끼운다). Voyage 호출도 테스트에서는 가짜로 바꾼다.

## 작업 방식

- 기능 하나씩: 추측(서버) → 화면 → 힌트
- 테스트를 먼저 쓰고, 사용자가 읽고 커밋한 뒤에 구현한다
- 다음 기능은 지금까지의 테스트가 모두 통과한 뒤 시작한다

## 하지 말 것

- 테스트를 고치거나 지우거나 건너뛰어서 통과시키지 않는다. 테스트가 틀렸다고 보이면 고치지 말고 이유를 말한다
- `spec/semantle.md`를 사용자가 시키지 않았는데 고치지 않는다
- `backend/.env`를 읽거나 키를 코드·로그·커밋에 넣지 않는다. 키는 환경 변수 `ANTHROPIC_API_KEY`, `VOYAGE_API_KEY`로만 읽는다
- `data/`는 루트에 있다. 서버에서는 `backend/`의 상대 경로가 아니라 저장소 루트 기준으로 찾는다
- `data/word_vectors.json`을 통째로 읽지 않는다(26MB). 확인이 필요하면 파이썬으로 일부만 본다
- 데이터 파일을 고치지 않는다
- 같은 문제를 두 번 고쳐도 안 되면 멈추고 알린다

## 알아 둘 것

- 목록에 없는 단어를 임베딩할 때 `input_type='document'`로 파일과 맞춘다. 다르면 유사도가 이상하게 낮다
- Claude 응답에서 `text` 블록만 골라 쓴다(`thinking` 블록이 먼저 올 수 있다)
- 힌트가 중간에 끊기면 `max_tokens`가 모자란 것이다
- 힌트는 정답, 첫 글자, 글자 수, 힌트용으로 넣어 준 가까운 단어를 말하면 안 된다
