/*
 * 화면 테스트용 가짜 서버. 진짜 서버(:8000)를 부르지 않고 fetch를 바꿔 끼운다.
 * 응답 모양은 spec/semantle.md "주소와 응답"을 그대로 따른다.
 *
 * ─────────────────────────────────────────────────────────────────────────
 * 화면(App)이 지켜야 할 접점 — 구현은 이것만 맞추면 된다
 * ─────────────────────────────────────────────────────────────────────────
 *  서버 호출   fetch('/api/...', { method, headers, body: JSON.stringify(...) })
 *              페이지가 열리면 GET /api/game 으로 상태를 받아 온다
 *  제목        <h1>  "Korean Semantle · 12월 8일 · 2/5 게임"
 *  입력 칸     role=textbox 하나. Enter로 보낸다
 *  오류 메시지 role=alert. 서버가 준 message를 그대로. 입력 칸 바로 아래
 *  버튼        "힌트 (n/3)" · "포기" · "새 게임"
 *  받은 힌트   data-testid="hints" 안의 listitem들 (1·2·3번째 차례로)
 *  결과        data-testid="result" — 축하 문구, 또는 정답과 가까운 단어 10개
 *  방금 단어   data-testid="last-guess" — 기록 표 위에 한 줄
 *  기록 표     role=table, aria-label="추측 기록". 머리 줄 + 추측마다 한 줄
 *              칸 순서: #번호 | 단어 | 유사도 | 순위 | 순위 막대
 *              유사도는 소수 둘째 자리까지 (52.30, 100.00)
 *  순위 막대   1000위 안: role=progressbar. 1000위 밖: 막대 없이 "멀어요"
 *  목록에 없는 단어  단어 칸 안에 aria-label="목록에 없는 단어"인 표시
 *  가까운 단어 10개  결과(data-testid="result") 안에 단어·유사도·순위
 */
import { vi } from 'vitest'

// 스펙 "막을 것"의 메시지
export const MESSAGES = {
  EMPTY: '단어를 입력해 주세요',
  HAS_SPACE: '띄어쓰기 없이 한 단어만 입력해 주세요',
  NOT_HANGUL: '한글로만 입력해 주세요',
  JAMO: '자음이나 모음만 따로 쓸 수 없어요',
  HAS_PARTICLE: '조사 없이 명사만 입력해 주세요',
  NOT_NOUN: '명사만 입력할 수 있어요',
  DUPLICATE: '이미 입력한 단어예요',
  GAME_OVER: '이 게임은 끝났어요. 새 게임을 눌러 주세요',
  HINT_LIMIT: '힌트를 모두 썼어요',
  NOT_FINISHED: '먼저 정답을 맞히거나 포기해 주세요',
  NO_MORE_GAMES: '오늘 게임 끝 이제 좀 쉬세요',
}

// 정답 '바다'일 때의 추측 결과. 순위는 데이터로 확인한 값, 유사도는 예시 값
export const GUESSES = {
  하늘: { similarity: 52.3, rank: 10, in_list: true },
  물고기: { similarity: 47.85, rank: 17, in_list: true },
  컴퓨터: { similarity: 21.07, rank: 1413, in_list: true },
  사막: { similarity: 45.12, rank: 30, in_list: false },
}

// 서버가 막는 입력 → 코드
export const BLOCKED = {
  바다가: 'HAS_PARTICLE',
  먹다: 'NOT_NOUN',
  sea: 'NOT_HANGUL',
}

// 정답 '바다'의 가까운 단어 10개 (2~11위). 단어·순서는 데이터 값, 유사도는 예시 값
export const NEAREST = [
  '바닷물', '바닷가', '해물', '해안', '물기', '강물', '호수', '파도', '하늘', '앞바다',
].map((word, i) => ({ no: null, word, similarity: 70 - i * 2, rank: i + 2, in_list: true }))

export function gameState(overrides = {}) {
  return {
    date: '2026-12-08',
    game_no: 1,
    games_per_day: 5,
    status: 'playing',
    guesses: [],
    last_guess: null,
    hints: [],
    hints_left: 3,
    answer: null,
    nearest: null,
    ...overrides,
  }
}

/**
 * fetch를 가짜 서버로 바꾼다. 상태는 이 함수가 돌려준 객체가 들고 있어서
 * 화면을 지우고 다시 그려도(= 새로고침) 남아 있다.
 *
 * @param {object} [opts]
 * @param {object} [opts.state]  시작 상태 (gameState에 덮어쓸 값)
 * @param {string} [opts.answer] 정답 (기본 '바다')
 * @returns {{ state: object, requests: {method: string, path: string, body: any}[] }}
 */
export function startFakeServer({ state: start = {}, answer = '바다' } = {}) {
  const s = gameState(start)
  const requests = []

  const reply = (status, body) =>
    new Response(JSON.stringify(body), {
      status,
      headers: { 'Content-Type': 'application/json' },
    })
  const fail = (code) => reply(400, { code, message: MESSAGES[code] })

  const view = () => ({
    ...s,
    guesses: [...s.guesses].sort((a, b) => b.similarity - a.similarity),
    answer: s.status === 'playing' ? null : answer,
    nearest: s.status === 'gave_up' ? NEAREST : null,
  })

  const routes = {
    'GET /api/game': () => reply(200, view()),

    'POST /api/guess': (body) => {
      if (s.status !== 'playing') return fail('GAME_OVER')
      const word = String(body?.word ?? '').trim()
      if (!word) return fail('EMPTY')
      if (BLOCKED[word]) return fail(BLOCKED[word])
      if (s.guesses.some((g) => g.word === word)) return fail('DUPLICATE')

      const correct = word === answer
      const data = correct
        ? { similarity: 100, rank: 1, in_list: true }
        : (GUESSES[word] ?? { similarity: 10, rank: 2500, in_list: true })
      const guess = { no: s.guesses.length + 1, word, ...data }
      s.guesses.push(guess)
      s.last_guess = guess
      if (correct) s.status = 'solved'
      return reply(200, { guess, correct, attempts: s.guesses.length })
    },

    'POST /api/give-up': () => {
      if (s.status !== 'playing') return fail('GAME_OVER')
      s.status = 'gave_up'
      return reply(200, view())
    },

    'POST /api/new-game': () => {
      if (s.status === 'playing') return fail('NOT_FINISHED')
      if (s.game_no >= s.games_per_day) return fail('NO_MORE_GAMES')
      Object.assign(s, gameState({ date: s.date, game_no: s.game_no + 1 }))
      return reply(200, view())
    },

    'POST /api/hint': () => {
      if (s.status !== 'playing') return fail('GAME_OVER')
      if (s.hints_left <= 0) return fail('HINT_LIMIT')
      const hint = `힌트 ${s.hints.length + 1}`
      s.hints.push(hint)
      s.hints_left -= 1
      return reply(200, { hint, hint_no: s.hints.length, hints_left: s.hints_left })
    },
  }

  vi.stubGlobal(
    'fetch',
    vi.fn(async (input, init = {}) => {
      const url = new URL(typeof input === 'string' ? input : input.url, 'http://localhost')
      const method = (init.method ?? 'GET').toUpperCase()
      const body = init.body ? JSON.parse(init.body) : undefined
      requests.push({ method, path: url.pathname, body })
      const route = routes[`${method} ${url.pathname}`]
      return route ? route(body) : reply(404, { code: 'NOT_FOUND', message: url.pathname })
    }),
  )

  return { state: s, requests }
}
