// 기록 · 모의고사 회차 (시연용 고정 데이터)
import { Link } from 'react-router'
import { Chip, PageHeader, QuestionList, SectionTitle } from '@/components/Page'
import { card, secondaryBtn } from '@/components/ui'
import { MOCK_QUESTIONS } from '@/features/demo/data'

export default function RecordMockPage() {
  return (
    <section>
      <PageHeader title="4회차 모의고사" right={<Chip>11.02</Chip>} />
      <div className={`${card} mb-3.5 px-4 py-3.5 text-center`}>
        <p className="text-xs text-muted">예상 수준</p>
        <b className="block font-num text-[44px] font-black leading-none text-sage">IM3</b>
        <span className="mt-1.5 inline-block text-[12.5px] font-bold text-[#3e8a6e]">▲ IM2</span>
      </div>
      <Link to="/mock/result" className={`${secondaryBtn} block`}>
        결과 리포트 다시 보기
      </Link>
      <SectionTitle>문항 15개</SectionTitle>
      <QuestionList items={MOCK_QUESTIONS} />
    </section>
  )
}
