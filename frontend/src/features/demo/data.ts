// 시연용 고정 데이터. 기록·모의고사·MY·스터디 화면은 아직 서버와 연결하지 않았다.

export const MOCK_QUESTIONS = [
  { no: 1, title: '자기소개', note: '필러 2' },
  { no: 2, title: '콤보 · 여행 묘사', note: '좋아요' },
  { no: 3, title: '콤보 · 여행 루틴', note: '좋아요' },
  { no: 4, title: '콤보 · 여행 경험', note: '시제 교정 2' },
  { no: 5, title: '콤보 · 카페 묘사', note: '좋아요' },
  { no: 6, title: '콤보 · 카페 루틴', note: '머뭇거림 1' },
  { no: 7, title: '콤보 · 카페 경험', note: '좋아요' },
  { no: 8, title: '돌발 · 재활용 묘사', note: '필러 1' },
  { no: 9, title: '돌발 · 재활용 루틴', note: '좋아요' },
  { no: 10, title: '돌발 · 재활용 경험', note: '좋아요' },
  { no: 11, title: '롤플레이 · 질문하기', note: '머뭇거림 1' },
  { no: 12, title: '롤플레이 · 문제 해결', note: '좋아요' },
  { no: 13, title: '롤플레이 · 관련 경험', note: '필러 2' },
  { no: 14, title: '비교 · 카페의 변화', note: '좋아요' },
  { no: 15, title: '이슈 · 일회용 컵', note: '좋아요' },
]

// 다음 시험 (시험 등록 기능 전까지 고정)
export const EXAM_DATE = new Date(2026, 10, 20)

export function dday(target: Date, now = new Date()): number {
  const day = (d: Date) => Date.UTC(d.getFullYear(), d.getMonth(), d.getDate())
  return Math.round((day(target) - day(now)) / 86_400_000)
}

// 스터디 'IH 정복반' 이번 주 알 (이름, 개수, 오늘 연습했는지). 첫 줄은 시연 계정
export const MEMBERS: [string, number, boolean][] = [
  ['픽알', 4, true],
  ['기정', 3, true],
  ['수민', 5, false],
  ['현우', 1, false],
  ['지원', 2, true],
  ['하늘', 4, false],
]
