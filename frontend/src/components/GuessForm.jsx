// 2. 입력 칸, 그 바로 아래 오류 메시지
import { useRef, useState } from 'react'

export default function GuessForm({ disabled, error, onGuess }) {
  const [text, setText] = useState('')
  const inputRef = useRef(null)

  async function submit(e) {
    e.preventDefault() // 페이지를 옮기지 않는다
    const accepted = await onGuess(text)
    if (accepted) {
      setText('')
    } else {
      // 막혔으면 글자는 남기고 커서를 입력 칸에 둔다 (바다가 → 바다로 바로 고칠 수 있게)
      inputRef.current?.focus()
    }
  }

  return (
    <form className="guess-form" onSubmit={submit}>
      <input
        ref={inputRef}
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="단어를 입력하고 Enter"
        disabled={disabled}
        autoFocus
        aria-invalid={Boolean(error)}
      />
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </form>
  )
}
