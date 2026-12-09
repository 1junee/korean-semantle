// 게임 상태와 동작을 한곳에 모은 훅. 화면 조각(components/)은 여기서 받은 값을 그리기만 한다.
import { useEffect, useState } from 'react'

import { getGame, postGiveUp, postGuess, postNewGame } from './api.js'

/** 추측 응답을 지금 상태에 반영한다 (서버 상태와 같은 모양을 유지) */
function applyGuess(game, { guess, correct }) {
  const next = { ...game, guesses: [...game.guesses, guess], last_guess: guess }
  if (correct) {
    next.status = 'solved'
    next.answer = guess.word
  }
  return next
}

export function useGame() {
  const [game, setGame] = useState(null) // GET /api/game 모양
  const [error, setError] = useState('') // 입력 칸 아래 오류 메시지
  const [notice, setNotice] = useState('') // 그 밖의 알림 (예: 오늘 게임 끝)

  // 페이지가 열리면(새로고침 포함) 서버에서 지금 상태를 받아 온다
  useEffect(() => {
    getGame()
      .then(setGame)
      .catch((e) => setNotice(e.message))
  }, [])

  /** 추측. 받아들여지면 true, 막히면 false (입력 칸이 글자를 지울지 정할 때 쓴다) */
  async function guess(word) {
    setError('')
    try {
      const res = await postGuess(word)
      setGame((g) => applyGuess(g, res))
      return true
    } catch (e) {
      setError(e.message)
      return false
    }
  }

  async function giveUp() {
    setError('')
    try {
      setGame(await postGiveUp())
    } catch (e) {
      setNotice(e.message)
    }
  }

  async function newGame() {
    setError('')
    setNotice('')
    try {
      setGame(await postNewGame())
    } catch (e) {
      setNotice(e.message) // NO_MORE_GAMES: "오늘 게임 끝 이제 좀 쉬세요"
    }
  }

  return { game, error, notice, guess, giveUp, newGame }
}
