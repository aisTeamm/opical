// 스터디 공용 조각: 멤버별 이번 주 알과 주간 목표 달성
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

/** 상세: 한 줄에 한 명. 알 개수 / 주간 목표, 채우면 "달성" */
export function MemberRows({ members, goal }: { members: MemberWeek[]; goal: number }) {
  return (
    <>
      {members.map((m) => (
        <div
          key={m.user_id}
          className="grid grid-cols-[32px_56px_1fr_auto_auto] items-center gap-2 border-b border-dashed border-line py-2 last:border-0"
        >
          <Avatar name={m.name} />
          <b className="truncate text-[13.5px]">
            {m.name}
            {m.is_me && <small className="ml-1 text-[10.5px] text-muted">나</small>}
          </b>
          <span className="flex flex-wrap gap-[3px]">
            <Eggs n={m.eggs_this_week} size={14} />
          </span>
          <em className="text-[11px] font-bold not-italic text-[#3e8a6e]">{m.today ? '오늘 ✓' : ''}</em>
          <span
            className={`min-w-11 rounded-full px-2 py-0.5 text-center font-num text-[11px] font-black ${
              m.eggs_this_week >= goal ? 'bg-sage text-white' : 'bg-soft text-muted'
            }`}
          >
            {m.eggs_this_week >= goal ? '달성' : `${m.eggs_this_week}/${goal}`}
          </span>
        </div>
      ))}
    </>
  )
}
