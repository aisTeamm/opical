/** "2026-11-02" → "11.02" */
export const shortDate = (iso: string) => `${Number(iso.slice(5, 7))}.${iso.slice(8, 10)}`

/** 오늘부터 target까지 남은 날 (D-day). 지났으면 음수 */
export function dday(target: Date, now = new Date()): number {
  const day = (d: Date) => Date.UTC(d.getFullYear(), d.getMonth(), d.getDate())
  return Math.round((day(target) - day(now)) / 86_400_000)
}

/** "2026-11-20" → "11월 20일" */
export const koreanDate = (iso: string) => `${Number(iso.slice(5, 7))}월 ${Number(iso.slice(8, 10))}일`

/** "2026-11-09" → "11월 9일 (월)" */
export function dayLabel(iso: string): string {
  const d = new Date(`${iso}T00:00:00`)
  return `${d.getMonth() + 1}월 ${d.getDate()}일 (${'일월화수목금토'[d.getDay()]})`
}
