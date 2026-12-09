// 추측 한 줄: #번호 | 단어 | 유사도 | 순위 | 순위 막대
// 기록 표와 "방금 넣은 단어" 줄이 함께 쓴다.
import RankBar from './RankBar.jsx'

export default function GuessRow({ guess }) {
  return (
    <tr>
      <td className="no">#{guess.no}</td>
      <td className="word">
        {guess.word}
        {!guess.in_list && (
          <span className="not-in-list" aria-label="목록에 없는 단어" title="목록에 없는 단어">
            *
          </span>
        )}
      </td>
      <td className="sim">{guess.similarity.toFixed(2)}</td>
      <td className="rank">{guess.rank.toLocaleString('ko-KR')}</td>
      <td className="bar">
        <RankBar rank={guess.rank} />
      </td>
    </tr>
  )
}
