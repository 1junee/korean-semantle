// 1. 게임 이름과 오늘 몇 번째 게임인지. 예: "Korean Semantle · 12월 8일 · 2/5 게임"

function formatDate(isoDate) {
  // '2026-12-08' → '12월 8일'. Date로 바꾸면 시간대 때문에 하루가 밀릴 수 있어 글자로 나눈다
  const [, month, day] = isoDate.split('-').map(Number)
  return `${month}월 ${day}일`
}

export default function Header({ game }) {
  return (
    <h1>
      Korean Semantle · {formatDate(game.date)} · {game.game_no}/{game.games_per_day} 게임
    </h1>
  )
}
