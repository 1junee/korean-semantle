// 4. 받은 힌트 (1·2·3번째 차례로)
export default function HintList({ hints }) {
  if (hints.length === 0) return null

  return (
    <ol className="hints" data-testid="hints">
      {hints.map((hint, i) => (
        <li key={i}>{hint}</li>
      ))}
    </ol>
  )
}
