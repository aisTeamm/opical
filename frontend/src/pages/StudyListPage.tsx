// 스터디 탭: 내 스터디(멤버별 이번 주 알), 모집 중인 스터디(참여)
import { useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { Chip, PageHeader, SectionTitle } from '@/components/Page'
import { MemberNests } from '@/components/Study'
import { card, smallBtn } from '@/components/ui'
import { joinStudy, useStudies } from '@/features/practice/api'
import { ApiError } from '@/lib/http'
import { studyInfo } from '@/lib/study'

export default function StudyListPage() {
  const { data, isPending } = useStudies()
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const [joining, setJoining] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)

  const join = async (id: number) => {
    setJoining(id)
    setError(null)
    try {
      await joinStudy(id)
      await queryClient.invalidateQueries({ queryKey: ['studies'] })
      navigate(`/studies/${id}`)
    } catch (e) {
      setError(e instanceof ApiError ? e.message : '참여하지 못했어요. 다시 눌러 주세요.')
    } finally {
      setJoining(null)
    }
  }

  return (
    <section>
      <PageHeader
        title="스터디"
        back={false}
        right={
          <Link to="/studies/new" className={`${card} block px-3 py-2 text-[12.5px] font-black text-sage`}>
            + 만들기
          </Link>
        }
      />
      {isPending && <p className="p-6 text-center text-sm text-muted">불러오는 중…</p>}

      <SectionTitle>내 스터디</SectionTitle>
      {data?.mine.length === 0 && (
        <p className="py-4 text-center text-sm text-muted">아직 들어간 스터디가 없어요. 아래에서 참여해 볼까요?</p>
      )}
      {data?.mine.map((s) => {
        const me = s.members.find((m) => m.is_me)
        const achieved = s.members.filter((m) => m.eggs_this_week >= s.weekly_goal).length
        return (
          <Link key={s.id} to={`/studies/${s.id}`} className={`${card} mb-3.5 block px-4 py-3.5`}>
            <div className="mb-1.5 flex items-center justify-between gap-2">
              <b className="text-[17px]">{s.name}</b>
              <Chip>목표 {s.target_level}</Chip>
            </div>
            <p className="text-[11.5px] text-muted">
              이번 주 · 주 {s.weekly_goal}일 목표 · 달성 {achieved}/{s.member_count}명
              {me && ` · 나 ${Math.min(me.eggs_this_week, s.weekly_goal)}/${s.weekly_goal}일`}
            </p>
            <MemberNests members={s.members} />
            <p className="mt-2.5 text-[12.5px] font-bold text-[#3e8a6e]">
              {me?.today ? '오늘 연습해서 자동으로 인증됐어요' : '오늘 알을 놓으면 자동으로 인증돼요'}
            </p>
          </Link>
        )
      })}

      <SectionTitle>모집 중인 스터디</SectionTitle>
      {data?.open.length === 0 && <p className="py-4 text-center text-sm text-muted">지금 모집 중인 스터디가 없어요</p>}
      {data?.open.map((s) => (
        <div key={s.id} className={`${card} mb-3.5 flex items-center justify-between gap-2.5 px-4 py-3.5`}>
          <div>
            <b className="text-[15px]">{s.name}</b>
            <p className="text-xs text-muted">{studyInfo(s)}</p>
          </div>
          <button className={`${smallBtn} flex-none basis-16`} disabled={joining !== null} onClick={() => void join(s.id)}>
            {joining === s.id ? '…' : '참여'}
          </button>
        </div>
      ))}
      {error && <p className="text-center text-[12.5px] font-bold text-alert">{error}</p>}
    </section>
  )
}
