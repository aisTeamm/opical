// MY 시험 카드 문구 (4가지 상태). MY 화면 오른쪽 위와 시험 화면이 같이 쓴다
import type { ExamStatus } from '@/api/types'
import { dday, koreanDate } from '@/lib/date'

/** [작은 제목, 큰 글자, 강조 줄] */
export function examLines(s: ExamStatus, now: Date): [string, string, string] {
  const e = s.exam
  if (s.state === 'upcoming' && e) {
    const d = dday(new Date(`${e.exam_date}T00:00:00`), now)
    return ['다음 시험', koreanDate(e.exam_date), d > 0 ? `D-${d}` : 'D-DAY']
  }
  if (s.state === 'needs_result' && e) return ['시험이 끝났어요', '결과 입력하기', `${koreanDate(e.exam_date)} 시험`]
  if (s.state === 'has_result' && e) return [`${koreanDate(e.exam_date)} 시험`, `${e.result_level} 받음`, '다음 시험 등록']
  return ['시험 날짜', '등록하기 +', '목표 등급도 함께']
}
