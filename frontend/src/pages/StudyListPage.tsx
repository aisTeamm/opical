// 스터디 탭 (시연용 고정 데이터)
import { Link } from 'react-router'
import { Avatar, Chip, MiniEgg, PageHeader, SectionTitle } from '@/components/Page'
import { card, smallBtn } from '@/components/ui'
import { MEMBERS } from '@/features/demo/data'

const RECRUITING = [
  ['AL 도전 직장인반', '목표 AL · 12월 시험 · 4/6명 · 주 3일'],
  ['IM2 첫 시험반', '목표 IM2 · 11월 시험 · 2/5명 · 주 5일'],
  ['새벽 6시 오픽', '목표 IH · 상시 · 5/8명 · 주 4일'],
]

export default function StudyListPage() {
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
      <SectionTitle>내 스터디</SectionTitle>
      <Link to="/studies/ih" className={`${card} block px-4 py-3.5`}>
        <div className="mb-1.5 flex items-center justify-between">
          <b className="text-[17px]">IH 정복반</b>
          <Chip>목표 IH · 11월 말 시험</Chip>
        </div>
        <p className="text-[11.5px] text-muted">이번 주 · 주 4일 목표</p>
        <div className="mt-2 grid grid-cols-6 gap-1.5">
          {MEMBERS.map(([name, eggs]) => (
            <div key={name} className="flex flex-col items-center gap-1">
              <Avatar name={name} />
              <span className="flex min-h-7 max-w-11 flex-wrap justify-center gap-px">
                {Array.from({ length: eggs }, (_, i) => (
                  <MiniEgg key={i} />
                ))}
              </span>
            </div>
          ))}
        </div>
        <p className="mt-2.5 text-[12.5px] font-bold text-[#3e8a6e]">오늘 연습해서 자동으로 인증됐어요</p>
      </Link>

      <SectionTitle>모집 중인 스터디</SectionTitle>
      {RECRUITING.map(([name, info]) => (
        <div key={name} className={`${card} mb-3.5 flex items-center justify-between gap-2.5 px-4 py-3.5`}>
          <div>
            <b className="text-[15px]">{name}</b>
            <p className="text-xs text-muted">{info}</p>
          </div>
          <button className={`${smallBtn} flex-none basis-16`}>참여</button>
        </div>
      ))}
    </section>
  )
}
