// 스터디 만들기 (시연용: 입력값은 저장하지 않고 상세 화면으로 간다)
import { Link } from 'react-router'
import { ChipGroup, PageHeader } from '@/components/Page'
import { cta } from '@/components/ui'

const field = 'mt-2 block w-full rounded-2xl bg-soft px-4 py-[13px] text-[13px] font-normal'
const label = 'mt-4 block text-[13px] font-bold'

export default function StudyCreatePage() {
  return (
    <section>
      <PageHeader title="스터디 만들기" />
      <label className={label}>
        스터디 이름
        <input className={field} placeholder="예: IH 정복반" />
      </label>
      <p className={label}>목표 등급</p>
      <ChipGroup items={['IM1', 'IM2', 'IM3', 'IH', 'AL']} initial={3} />
      <label className={label}>
        시험 예정일
        <input type="date" className={field} defaultValue="2026-11-28" />
      </label>
      <p className={label}>인원</p>
      <ChipGroup items={['4명', '6명', '8명']} initial={1} />
      <p className={label}>
        주간 인증 목표 <small className="ml-1.5 font-normal text-muted">그날 알을 놓으면 자동 인증</small>
      </p>
      <ChipGroup items={['주 3일', '주 4일', '주 5일']} initial={1} />
      <p className={label}>답변 공유</p>
      <ChipGroup items={['원하는 사람만', '모두 공유']} />
      <Link to="/studies/ih" replace className={`${cta} mt-4`}>
        스터디 만들기
      </Link>
    </section>
  )
}
