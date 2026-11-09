// AI 받아쓰기(words) → "내 답변" 조각: 보통 단어, 필러(회색), 3초 넘게 멈춘 곳(…), 고칠 곳(밑줄)
import type { AnalyzeResult, Correction, Word } from '@/api/types'

export type Piece =
  | { kind: 'word'; text: string; fix: number | null } // fix = corrections 번호
  | { kind: 'filler'; text: string }
  | { kind: 'pause' }

const FILLERS = new Set(['um', 'uh', 'er', 'erm', 'hmm', 'mm'])
const PAUSE_SEC = 3

const norm = (s: string) => s.toLowerCase().replace(/[^a-z']/g, '')

// ponytail: AI가 밑줄 위치(start_word/end_word)를 주기 전까지 original 문구를 받아쓰기에서 찾는다.
// 같은 문구가 여러 번 나오면 아직 밑줄이 없는 첫 번째 곳에 긋는다.
function locate(words: Word[], fillerAt: boolean[], corrections: Correction[]): (number | null)[] {
  const fixAt: (number | null)[] = words.map(() => null)
  const idx = words.map((_, i) => i).filter((i) => !fillerAt[i])
  corrections.forEach((c, ci) => {
    const target = c.original.split(/\s+/).map(norm).filter(Boolean)
    if (!target.length) return
    for (let k = 0; k + target.length <= idx.length; k++) {
      const span = idx.slice(k, k + target.length)
      if (span.every((wi, j) => norm(words[wi]?.word ?? '') === target[j] && fixAt[wi] === null)) {
        span.forEach((wi) => (fixAt[wi] = ci))
        return
      }
    }
  })
  return fixAt
}

/** 단어별 시간이 없으면(OpenAI 받아쓰기 모델) 받아쓰기 문장을 단어로 나눠 쓴다. 이때 멈춤(…)은 표시하지 않는다 */
export function wordsOf(transcript: AnalyzeResult['transcript']): Word[] {
  if (transcript.words.length) return transcript.words
  return transcript.text
    .split(/\s+/)
    .filter(Boolean)
    .map((word) => ({ word, start: 0, end: 0, accuracy: null }))
}

/** 같은 고칠 곳에 속한 이웃 단어는 한 조각으로 합친다 (밑줄 하나) */
export function buildPieces(words: Word[], corrections: Correction[]): Piece[] {
  const fillerAt = words.map((w) => FILLERS.has(norm(w.word)))
  const fixAt = locate(words, fillerAt, corrections)
  const out: Piece[] = []
  words.forEach((w, i) => {
    const before = words[i - 1]
    if (before && w.start - before.end >= PAUSE_SEC) out.push({ kind: 'pause' })
    const prev = out[out.length - 1]
    const fix = fixAt[i] ?? null
    if (fillerAt[i]) out.push({ kind: 'filler', text: w.word })
    else if (prev?.kind === 'word' && fix !== null && prev.fix === fix) prev.text += ` ${w.word}`
    else out.push({ kind: 'word', text: w.word, fix })
  })
  return out
}

export type Level = 'good' | 'ok' | 'practice'
export const LEVEL_LABEL: Record<Level, string> = { good: '좋아요', ok: '보통', practice: '연습 필요' }

// ponytail: 기준값은 우리가 정한 첫 안. AI 팀원과 기준을 맞추면 바꾼다
export const levelOf = {
  score: (v: number): Level => (v >= 80 ? 'good' : v >= 60 ? 'ok' : 'practice'), // 발음·유창성·운율
  wpm: (v: number): Level => (v >= 100 && v <= 150 ? 'good' : v >= 80 && v <= 170 ? 'ok' : 'practice'),
  filler: (n: number): Level => (n <= 2 ? 'good' : n <= 5 ? 'ok' : 'practice'),
  pause: (n: number): Level => (n === 0 ? 'good' : n <= 2 ? 'ok' : 'practice'),
}

/** 다시 해보기 결과 맨 위 비교 한 줄. 죄책감 주는 표현 대신 숫자로 보여 준다 */
export function compareText(
  prev: { filler_count: number; fix_count: number },
  cur: { filler_count: number; fix_count: number },
): string {
  const better = cur.fix_count < prev.fix_count || cur.filler_count < prev.filler_count
  const worse = cur.fix_count > prev.fix_count || cur.filler_count > prev.filler_count
  const head = better && !worse ? '이전 시도보다 좋아졌어요' : better || worse ? '이전 시도와 비교해 보세요' : '이전 시도와 비슷해요'
  return `${head} · 고칠 곳 ${prev.fix_count} → ${cur.fix_count}, 필러 ${prev.filler_count} → ${cur.filler_count}`
}
