// 테스트 파일마다 먼저 실행된다.
import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach, vi } from 'vitest'

afterEach(() => {
  cleanup() // 그린 화면 지우기
  vi.unstubAllGlobals() // 가짜 fetch 되돌리기
})
