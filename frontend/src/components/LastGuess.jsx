// 6. 방금 넣은 단어 한 줄 (기록 표 위에 한 번 더)
import GuessRow from './GuessRow.jsx'

export default function LastGuess({ guess }) {
  if (!guess) return null

  return (
    <table className="last-guess" data-testid="last-guess" aria-label="방금 넣은 단어">
      <tbody>
        <GuessRow guess={guess} />
      </tbody>
    </table>
  )
}
