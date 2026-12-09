// 5. 정답을 맞혔거나 포기했을 때의 결과
export default function Result({ game }) {
  if (game.status === 'solved') {
    return (
      <section className="result solved" data-testid="result">
        <p>정답! {game.guesses.length}번 만에 맞혔어요</p>
      </section>
    )
  }

  if (game.status === 'gave_up') {
    return (
      <section className="result gave-up" data-testid="result">
        <p>
          정답은 <strong>{game.answer}</strong>
        </p>
        <p>정답과 가까운 단어</p>
        <ol className="nearest">
          {game.nearest.map((n) => (
            <li key={n.word}>
              <span className="word">{n.word}</span>
              <span className="sim">{n.similarity.toFixed(2)}</span>
              <span className="rank">{n.rank}위</span>
            </li>
          ))}
        </ol>
      </section>
    )
  }

  return null
}
