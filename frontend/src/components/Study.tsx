// 스터디 공용 조각: 멤버별 이번 주 알
import type { MemberWeek } from '@/api/types'
import { Avatar, MiniEgg } from '@/components/Page'

function Eggs({ n, size }: { n: number; size: number }) {
  return (
    <>
      {Array.from({ length: n }, (_, i) => (
        <MiniEgg key={i} size={size} />
      ))}
    </>
  )
}

/** 목록 카드: 멤버 동그라미 아래에 작은 알 */
export function MemberNests({ members }: { members: MemberWeek[] }) {
  return (
    <div className="mt-2 grid grid-cols-6 gap-1.5">
      {members.map((m) => (
        <div key={m.user_id} className="flex flex-col items-center gap-1">
          <Avatar name={m.name} />
          <span className="flex min-h-7 max-w-11 flex-wrap justify-center gap-px">
            <Eggs n={m.eggs_this_week} size={11} />
          </span>
        </div>
      ))}
    </div>
  )
}

/** 상세: 한 줄에 한 명 */
export function MemberRows({ members }: { members: MemberWeek[] }) {
  return (
    <>
      {members.map((m) => (
        <div
          key={m.user_id}
          className="grid grid-cols-[32px_56px_1fr_auto] items-center gap-2 border-b border-dashed border-line py-2 last:border-0"
        >
          <Avatar name={m.name} />
          <b className="truncate text-[13.5px]">
            {m.name}
            {m.is_me && <small className="ml-1 text-[10.5px] text-muted">나</small>}
          </b>
          <span className="flex flex-wrap gap-[3px]">
            <Eggs n={m.eggs_this_week} size={14} />
          </span>
          {m.today && <em className="text-[11px] font-bold not-italic text-[#3e8a6e]">오늘 ✓</em>}
        </div>
      ))}
    </>
  )
}
