// 7. 기록 표. 유사도가 높은 순
import GuessRow from './GuessRow.jsx'

export default function GuessTable({ guesses }) {
  const sorted = [...guesses].sort((a, b) => b.similarity - a.similarity)

  return (
    <table className="guess-table" aria-label="추측 기록">
      <thead>
        <tr>
          <th>#</th>
          <th>단어</th>
          <th>유사도</th>
          <th>순위</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        {sorted.map((g) => (
          <GuessRow key={g.word} guess={g} />
        ))}
      </tbody>
    </table>
  )
}
