/*
 * 화면 테스트. 스펙: spec/semantle.md "확인할 것 > 화면", "화면".
 * 서버는 부르지 않는다 (src/test/fakeServer.js). 화면이 지킬 접점도 그 파일 머리에 있다.
 */
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, test } from 'vitest'

import App from './App.jsx'
import { GUESSES, NEAREST, startFakeServer } from './test/fakeServer.js'

// --- 도우미 -------------------------------------------------------------------

/** 가짜 서버를 켜고 화면을 그린 뒤, 첫 상태를 받아 올 때까지 기다린다. */
async function open(opts) {
  const server = startFakeServer(opts)
  const user = userEvent.setup()
  const view = render(<App />)
  await screen.findByRole('heading', { name: /\d\/5 게임/ })
  return { server, user, view }
}

const input = () => screen.getByRole('textbox')
const table = () => screen.getByRole('table', { name: '추측 기록' })
const hintButton = () => screen.getByRole('button', { name: /^힌트/ })
const giveUpButton = () => screen.getByRole('button', { name: '포기' })
const newGameButton = () => screen.getByRole('button', { name: '새 게임' })

/** 기록 표의 추측 줄들 (머리 줄 제외) */
function rows() {
  return within(table())
    .getAllByRole('row')
    .filter((row) => within(row).queryAllByRole('cell').length > 0)
}

/** 추측 줄 하나의 칸 글자 */
function cellTexts(row) {
  return within(row)
    .getAllByRole('cell')
    .map((cell) => cell.textContent.trim())
}

/** 줄에서 단어 칸 찾기 */
function rowOf(word) {
  return rows().find((row) => cellTexts(row)[1].includes(word))
}

async function guess(user, word) {
  await user.clear(input())
  await user.type(input(), `${word}{Enter}`)
}

/** a가 문서에서 b보다 앞에 있는가 */
function isBefore(a, b) {
  return Boolean(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)
}

// --- 첫 화면 ------------------------------------------------------------------

describe('첫 화면', () => {
  test('게임 이름, 날짜, 몇 번째 게임인지가 제목에 나온다', async () => {
    await open({ state: { game_no: 2 } })
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
      'Korean Semantle · 12월 8일 · 2/5 게임',
    )
  })

  test('페이지가 열리면 서버에서 지금 게임 상태를 받아 온다', async () => {
    const { server } = await open()
    expect(server.requests).toContainEqual({ method: 'GET', path: '/api/game', body: undefined })
  })

  test('입력 칸, 빈 기록 표, 힌트 (3/3) 버튼이 있다', async () => {
    await open()
    expect(input()).toBeEnabled()
    expect(rows()).toHaveLength(0)
    expect(hintButton()).toHaveTextContent('힌트 (3/3)')
    expect(hintButton()).toBeEnabled()
    expect(giveUpButton()).toBeEnabled()
  })
})

// --- 추측 ---------------------------------------------------------------------

describe('추측', () => {
  test('단어를 넣으면 기록 표에 #번호, 단어, 유사도, 순위, 순위 막대가 나온다', async () => {
    const { user } = await open()
    await guess(user, '하늘')

    await waitFor(() => expect(rows()).toHaveLength(1))
    const [row] = rows()
    const [no, word, sim, rank] = cellTexts(row)
    expect(no).toBe('#1')
    expect(word).toContain('하늘')
    expect(sim).toBe(GUESSES.하늘.similarity.toFixed(2)) // 52.30
    expect(rank).toBe('10')
    expect(within(row).getByRole('progressbar')).toBeInTheDocument()
  })

  test('보낸 단어는 서버에 그대로 간다', async () => {
    const { user, server } = await open()
    await guess(user, '하늘')
    await waitFor(() =>
      expect(server.requests).toContainEqual({
        method: 'POST',
        path: '/api/guess',
        body: { word: '하늘' },
      }),
    )
  })

  test('받아들여지면 입력 칸이 비워진다', async () => {
    const { user } = await open()
    await guess(user, '하늘')
    await waitFor(() => expect(rows()).toHaveLength(1))
    expect(input()).toHaveValue('')
  })

  test('기록 표는 유사도가 높은 순이다', async () => {
    const { user } = await open()
    await guess(user, '컴퓨터')
    await guess(user, '하늘')
    await guess(user, '물고기')

    await waitFor(() => expect(rows()).toHaveLength(3))
    expect(rows().map((row) => cellTexts(row)[1])).toEqual(['하늘', '물고기', '컴퓨터'])
    expect(rows().map((row) => cellTexts(row)[0])).toEqual(['#2', '#3', '#1'])
  })

  test('방금 넣은 단어는 표 위에 한 줄 더 나온다', async () => {
    const { user } = await open()
    await guess(user, '하늘')
    await guess(user, '컴퓨터')

    await waitFor(() => expect(screen.getByTestId('last-guess')).toHaveTextContent('컴퓨터'))
    const last = screen.getByTestId('last-guess')
    expect(last).toHaveTextContent('#2')
    expect(last).not.toHaveTextContent('하늘')
    expect(isBefore(last, table())).toBe(true)
  })

  test('목록에 없는 단어에는 표시가 붙고, 목록 단어에는 없다', async () => {
    const { user } = await open()
    await guess(user, '사막')
    await guess(user, '하늘')
    await waitFor(() => expect(rows()).toHaveLength(2))

    expect(within(rowOf('사막')).getByLabelText('목록에 없는 단어')).toBeInTheDocument()
    expect(within(rowOf('하늘')).queryByLabelText('목록에 없는 단어')).not.toBeInTheDocument()
  })

  test('1000위 밖 단어는 막대 대신 "멀어요"가 나온다', async () => {
    const { user } = await open()
    await guess(user, '컴퓨터') // 1,413위
    await waitFor(() => expect(rows()).toHaveLength(1))

    const [row] = rows()
    expect(within(row).getByText('멀어요')).toBeInTheDocument()
    expect(within(row).queryByRole('progressbar')).not.toBeInTheDocument()
  })
})

// --- 막힌 입력 ----------------------------------------------------------------

describe('막힌 입력', () => {
  test('입력 칸 아래에 메시지가 뜨고, 글자가 남고, 커서가 입력 칸에 있다', async () => {
    const { user } = await open()
    await guess(user, '바다가')

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('조사 없이 명사만 입력해 주세요')
    expect(isBefore(input(), alert)).toBe(true)
    expect(input()).toHaveValue('바다가')
    expect(input()).toHaveFocus()
    expect(rows()).toHaveLength(0)
  })

  test('다음 입력을 보내면 메시지가 사라진다', async () => {
    const { user } = await open()
    await guess(user, '바다가')
    await screen.findByRole('alert')

    await guess(user, '하늘')
    await waitFor(() => expect(rows()).toHaveLength(1))
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  test('이미 넣은 단어도 서버 메시지를 보여 주고 기록은 그대로다', async () => {
    const { user } = await open()
    await guess(user, '하늘')
    await waitFor(() => expect(rows()).toHaveLength(1))
    await guess(user, '하늘')

    expect(await screen.findByRole('alert')).toHaveTextContent('이미 입력한 단어예요')
    expect(rows()).toHaveLength(1)
  })
})

// --- 정답 · 포기 --------------------------------------------------------------

describe('게임이 끝날 때', () => {
  test('정답을 맞히면 "정답! N번 만에 맞혔어요"가 뜨고, 입력 칸·힌트·포기가 꺼진다', async () => {
    const { user } = await open()
    await guess(user, '하늘')
    await guess(user, '물고기')
    await guess(user, '바다')

    const result = await screen.findByTestId('result')
    expect(result).toHaveTextContent('정답! 3번 만에 맞혔어요')
    expect(input()).toBeDisabled()
    expect(hintButton()).toBeDisabled()
    expect(giveUpButton()).toBeDisabled()
    expect(newGameButton()).toBeEnabled()
  })

  test('맞힌 정답이 기록 표 맨 위에 1위로 나온다', async () => {
    const { user } = await open()
    await guess(user, '하늘')
    await guess(user, '바다')
    await screen.findByTestId('result')

    expect(cellTexts(rows()[0]).slice(0, 4)).toEqual(['#2', '바다', '100.00', '1'])
  })

  test('포기하면 정답과 가까운 단어 10개가 뜨고, 입력 칸·힌트·포기가 꺼진다', async () => {
    const { user } = await open()
    await user.click(giveUpButton())

    const result = await screen.findByTestId('result')
    expect(result).toHaveTextContent('바다')
    for (const n of NEAREST) {
      expect(result).toHaveTextContent(n.word)
      expect(result).toHaveTextContent(n.similarity.toFixed(2))
    }
    expect(input()).toBeDisabled()
    expect(hintButton()).toBeDisabled()
    expect(giveUpButton()).toBeDisabled()
    expect(newGameButton()).toBeEnabled()
  })

  test('가까운 단어 10개는 순위 2~11위 차례로 나온다', async () => {
    const { user } = await open()
    await user.click(giveUpButton())
    const text = (await screen.findByTestId('result')).textContent

    const start = text.indexOf(NEAREST[0].word)
    const positions = NEAREST.map((n) => text.indexOf(n.word, start))
    expect(positions.every((p) => p >= 0)).toBe(true)
    expect(positions).toEqual([...positions].sort((a, b) => a - b))
  })
})

// --- 새 게임 ------------------------------------------------------------------

describe('새 게임', () => {
  test('새 게임 버튼은 게임이 끝났을 때만 켜진다', async () => {
    const { user } = await open()
    expect(newGameButton()).toBeDisabled()

    await guess(user, '하늘')
    await waitFor(() => expect(rows()).toHaveLength(1))
    expect(newGameButton()).toBeDisabled()

    await user.click(giveUpButton())
    await screen.findByTestId('result')
    expect(newGameButton()).toBeEnabled()
  })

  test('새 게임을 누르면 기록·결과가 비워지고 다음 게임으로 넘어간다', async () => {
    const { user } = await open()
    await guess(user, '하늘')
    await user.click(giveUpButton())
    await screen.findByTestId('result')

    await user.click(newGameButton())
    await screen.findByRole('heading', { name: /2\/5 게임/ })
    expect(rows()).toHaveLength(0)
    expect(screen.queryByTestId('result')).not.toBeInTheDocument()
    expect(screen.queryByTestId('last-guess')).not.toBeInTheDocument()
    expect(input()).toBeEnabled()
    expect(hintButton()).toHaveTextContent('힌트 (3/3)')
    expect(newGameButton()).toBeDisabled()
  })

  test('5번째 게임이 끝난 뒤 새 게임을 누르면 "오늘 게임 끝 이제 좀 쉬세요"가 뜬다', async () => {
    const { user } = await open({ state: { game_no: 5, status: 'gave_up' } })
    await user.click(newGameButton())

    expect(await screen.findByText('오늘 게임 끝 이제 좀 쉬세요')).toBeInTheDocument()
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('5/5 게임')
  })
})

// --- 힌트 표시 (힌트 요청 흐름은 힌트 기능 차례에서) ----------------------------

describe('힌트 표시', () => {
  test('힌트 버튼에 남은 횟수가 나오고, 0이면 꺼진다', async () => {
    await open({ state: { hints: ['가', '나', '다'], hints_left: 0 } })
    expect(hintButton()).toHaveTextContent('힌트 (0/3)')
    expect(hintButton()).toBeDisabled()
  })

  test('받은 힌트는 힌트 버튼 아래에 1·2·3번째 차례로 쌓인다', async () => {
    await open({ state: { hints: ['첫 힌트', '둘째 힌트'], hints_left: 1 } })
    const hints = screen.getByTestId('hints')
    const items = within(hints).getAllByRole('listitem')
    expect(items.map((li) => li.textContent.trim())).toEqual(['첫 힌트', '둘째 힌트'])
    expect(isBefore(hintButton(), hints)).toBe(true)
  })
})

// --- 새로고침 -----------------------------------------------------------------

describe('새로고침', () => {
  test('새로고침해도 기록, 방금 넣은 단어, 받은 힌트, 남은 힌트 횟수가 그대로다', async () => {
    const { user, server, view } = await open({
      state: { hints: ['바닷가에서 볼 수 있어요'], hints_left: 2 },
    })
    await guess(user, '물고기')
    await guess(user, '하늘')
    await waitFor(() => expect(rows()).toHaveLength(2))

    // 새로고침 = 화면을 지우고 다시 그린다. 상태는 서버(가짜)에 남아 있다
    view.unmount()
    render(<App />)
    await waitFor(() => expect(rows()).toHaveLength(2))

    expect(rows().map((row) => cellTexts(row)[1])).toEqual(['하늘', '물고기'])
    expect(screen.getByTestId('last-guess')).toHaveTextContent('하늘')
    expect(screen.getByTestId('hints')).toHaveTextContent('바닷가에서 볼 수 있어요')
    expect(hintButton()).toHaveTextContent('힌트 (2/3)')
    expect(server.requests.filter((r) => r.path === '/api/game')).toHaveLength(2)
  })
})
