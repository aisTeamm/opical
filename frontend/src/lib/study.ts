import type { StudyOut } from '@/api/types'
import { koreanDate } from '@/lib/date'

/** 목표 IH · 11월 28일 시험 · 4/6명 · 주 3일 */
export function studyInfo(s: StudyOut): string {
  const exam = s.exam_date ? `${koreanDate(s.exam_date)} 시험` : '상시'
  return `목표 ${s.target_level} · ${exam} · ${s.member_count}/${s.capacity}명 · 주 ${s.weekly_goal}일`
}
