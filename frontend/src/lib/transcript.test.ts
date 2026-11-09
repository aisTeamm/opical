import type { Correction, Word } from '@/api/types'
import { buildPieces, compareText, levelOf, wordsOf } from '@/lib/transcript'

const w = (word: string, start: number): Word => ({ word, start, end: start + 0.3, accuracy: null })
const fix = (original: string): Correction => ({ original, corrected: '-', category: 'grammar', explanation: '-' })

describe('buildPieces', () => {
  it('필러, 3초 멈춤, 여러 단어 밑줄을 나눈다', () => {
    const words = [w('I', 0), w('um', 0.4), w('study', 0.8), w('for', 1.2), w('two', 1.6), w('hour.', 2.0), w('So', 6.0)]
    const pieces = buildPieces(words, [fix('study for two hour')])

    expect(pieces.map((p) => p.kind)).toEqual(['word', 'filler', 'word', 'pause', 'word'])
    // 문장부호(hour.)가 붙어 있어도 찾고, 네 단어를 밑줄 하나로 합친다
    expect(pieces[2]).toEqual({ kind: 'word', text: 'study for two hour.', fix: 0 })
  })

  it('같은 문구는 아직 밑줄이 없는 곳에 하나씩, 못 찾으면 긋지 않는다', () => {
    const words = [w('run', 0), w('and', 0.4), w('run', 0.8)]
    const pieces = buildPieces(words, [fix('run'), fix('run'), fix('swim')])
    expect(pieces.map((p) => (p.kind === 'word' ? p.fix : 'x'))).toEqual([0, null, 1])
  })
})

describe('wordsOf', () => {
  it('단어별 시간이 없으면 받아쓰기 문장으로 필러·밑줄을 그린다', () => {
    const words = wordsOf({ text: 'Well, um, it have big windows.', words: [] })
    const pieces = buildPieces(words, [fix('It have big windows.')])
    expect(pieces.map((p) => p.kind)).toEqual(['word', 'filler', 'word'])
    expect(pieces[2]).toEqual({ kind: 'word', text: 'it have big windows.', fix: 0 })
  })
})

describe('levelOf', () => {
  it('지표 기준', () => {
    expect(levelOf.score(82)).toBe('good')
    expect(levelOf.wpm(118)).toBe('good')
    expect(levelOf.wpm(175)).toBe('practice')
    expect(levelOf.filler(4)).toBe('ok')
    expect(levelOf.pause(0)).toBe('good')
  })
})

describe('compareText', () => {
  it('나아졌을 때와 비슷할 때', () => {
    expect(compareText({ filler_count: 2, fix_count: 1 }, { filler_count: 1, fix_count: 0 })).toBe(
      '이전 시도보다 좋아졌어요 · 고칠 곳 1 → 0, 필러 2 → 1',
    )
    expect(compareText({ filler_count: 0, fix_count: 0 }, { filler_count: 0, fix_count: 0 })).toMatch(/^이전 시도와 비슷해요/)
  })
})
