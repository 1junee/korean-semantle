// 서버 요청은 모두 여기서 한다 (trip-mate의 api.js와 같은 역할).
// 주소는 '/api/...'로만 쓴다. 개발 중에는 Vite가 :8000 서버로 넘겨 준다 (vite.config.js의 proxy).

/** 서버가 돌려준 실패 {code, message}를 담는 오류 */
export class ApiError extends Error {
  constructor(code, message, status) {
    super(message)
    this.code = code
    this.status = status
  }
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    ...options,
    headers: {
      ...(options.body ? { 'Content-Type': 'application/json' } : {}),
      ...options.headers,
    },
  })
  const body = await res.json().catch(() => null)
  if (!res.ok) {
    throw new ApiError(
      body?.code ?? 'UNKNOWN',
      body?.message ?? '잠시 후 다시 해 주세요',
      res.status,
    )
  }
  return body
}

/** 지금 게임 상태 */
export const getGame = () => api('/api/game')

/** 단어 하나 추측 → { guess, correct, attempts } */
export const postGuess = (word) =>
  api('/api/guess', { method: 'POST', body: JSON.stringify({ word }) })

/** 포기 → 끝난 게임 상태 */
export const postGiveUp = () => api('/api/give-up', { method: 'POST' })

/** 새 게임 → 새 게임 상태 */
export const postNewGame = () => api('/api/new-game', { method: 'POST' })
