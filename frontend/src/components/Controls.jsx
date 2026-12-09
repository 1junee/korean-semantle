// 3. 버튼 줄: 힌트 (2/3) · 포기 · 새 게임
const HINTS_PER_GAME = 3

export default function Controls({ game, onGiveUp, onNewGame }) {
  const over = game.status !== 'playing'

  return (
    <div className="controls">
      {/* 힌트 요청은 힌트 기능 차례에 연결한다. 지금은 남은 횟수와 켜짐/꺼짐만 */}
      <button type="button" disabled={over || game.hints_left <= 0}>
        힌트 ({game.hints_left}/{HINTS_PER_GAME})
      </button>
      <button type="button" onClick={onGiveUp} disabled={over}>
        포기
      </button>
      <button type="button" onClick={onNewGame} disabled={!over}>
        새 게임
      </button>
    </div>
  )
}
