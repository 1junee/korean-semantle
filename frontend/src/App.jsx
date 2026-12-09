// 화면 조각을 스펙 "화면"의 순서(1~7)대로 놓는다. 상태와 동작은 useGame이 들고 있다.
import './App.css'
import Controls from './components/Controls.jsx'
import GuessForm from './components/GuessForm.jsx'
import GuessTable from './components/GuessTable.jsx'
import Header from './components/Header.jsx'
import HintList from './components/HintList.jsx'
import LastGuess from './components/LastGuess.jsx'
import Result from './components/Result.jsx'
import { useGame } from './useGame.js'

export default function App() {
  const { game, error, notice, guess, giveUp, newGame } = useGame()

  if (!game) {
    return (
      <main className="app">
        <h1>Korean Semantle</h1>
        {notice && <p className="notice">{notice}</p>}
      </main>
    )
  }

  const over = game.status !== 'playing'

  return (
    <main className="app">
      <Header game={game} />
      <GuessForm disabled={over} error={error} onGuess={guess} />
      <Controls game={game} onGiveUp={giveUp} onNewGame={newGame} />
      <HintList hints={game.hints} />
      <Result game={game} />
      {notice && (
        <p className="notice" role="status">
          {notice}
        </p>
      )}
      <LastGuess guess={game.last_guess} />
      <GuessTable guesses={game.guesses} />
    </main>
  )
}
