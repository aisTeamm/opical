// 스터디 상세: 멤버별 이번 주 알과 주간 목표 달성, 오늘 인증(알을 놓은 멤버). 녹음 답변은 공유하지 않는다
import { useParams } from 'react-router'
import { Avatar, Chip, PageHeader, SectionTitle } from '@/components/Page'
import { MemberRows } from '@/components/Study'
import { card } from '@/components/ui'
import { useStudy } from '@/features/practice/api'
import { studyInfo } from '@/lib/study'

export default function StudyDetailPage() {
  const { studyId = '' } = useParams()
  const { data: s, isPending } = useStudy(studyId)

  if (isPending) return <p className="p-10 text-center text-muted">불러오는 중…</p>
  if (!s) return <p className="p-10 text-center text-muted">스터디를 찾을 수 없어요</p>
  const certified = s.members.filter((m) => m.today)
  const achieved = s.members.filter((m) => m.eggs_this_week >= s.weekly_goal).length

  return (
    <section>
      <PageHeader title={s.name} right={<Chip>{s.member_count}명</Chip>} />
      <p className="-mt-1.5 mb-3 text-xs text-muted">{studyInfo(s)}</p>

      <div className={`${card} px-4 py-3.5`}>
        <div className="mb-1.5 flex items-center justify-between">
          <b className="text-[17px]">이번 주 알</b>
          <span className="text-[11.5px] text-muted">
            주 {s.weekly_goal}일 목표 · <b className="text-sage">달성 {achieved}명</b>
          </span>
        </div>
        <MemberRows members={s.members} goal={s.weekly_goal} />
      </div>

      <SectionTitle hint="그날 알을 놓으면 자동으로 올라가요">오늘 인증</SectionTitle>
      {certified.length === 0 && (
        <p className="py-4 text-center text-sm text-muted">아직 오늘 알을 놓은 멤버가 없어요</p>
      )}
      {certified.map((m) => (
        <div key={m.user_id} className={`${card} mb-3.5 flex items-center gap-2.5 px-4 py-3.5`}>
          <Avatar name={m.name} />
          <p className="text-[13.5px]">
            <b>{m.name}</b>님이 오늘 연습해서 알을 놓았어요
          </p>
        </div>
      ))}
    </section>
  )
}
