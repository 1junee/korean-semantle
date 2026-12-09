// 순위 막대. 1000위 안만 그린다: 1위가 꽉 찬 막대, 1000위가 거의 빈 막대. 1000위 밖은 "멀어요"
const LIMIT = 1000

export default function RankBar({ rank }) {
  if (rank > LIMIT) return <span className="far">멀어요</span>

  const percent = ((LIMIT - rank + 1) / LIMIT) * 100
  return (
    <div
      className="rank-bar"
      role="progressbar"
      aria-label="순위 막대"
      aria-valuemin={1}
      aria-valuemax={LIMIT}
      aria-valuenow={rank}
    >
      <div className="rank-bar-fill" style={{ width: `${percent}%` }} />
    </div>
  )
}
