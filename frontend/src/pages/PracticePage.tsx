// 연습 탭. 오늘의 연습만 실제로 동작하고, 유형별 연습은 시연 버전에서 보여 주기만 한다.
import { useState } from 'react'
import { Link } from 'react-router'
import { PageHeader, SectionTitle } from '@/components/Page'
import { card } from '@/components/ui'
import { useTodayQuestion } from '@/features/practice/api'

const TYPES = ['자기소개', '묘사', '루틴', '경험', '롤플레이', '돌발', '비교']
const WEAK = '롤플레이'

export default function PracticePage() {
  const { data: q } = useTodayQuestion()
  const [notice, setNotice] = useState(false)

  return (
    <section>
      <PageHeader title="연습" back={false} />
      <Link to="/practice/run" className="my-3 flex items-center justify-between rounded-xl bg-sage py-4 pl-5 pr-4 text-white">
        <span>
          <small className="block text-xs font-bold opacity-85">오늘의 연습</small>
          <b className="my-0.5 block text-[21px] font-black">{q ? `${q.topic} · ${q.type}` : '…'}</b>
          <em className="text-[11.5px] not-italic opacity-85">앱이 골랐어요 · 약 3분</em>
        </span>
        <i className="grid h-[46px] w-[46px] place-items-center rounded-full bg-white/15 text-xl not-italic">→</i>
      </Link>

      <SectionTitle hint="유형을 고르면 앱이 1문항을 골라요 · 같은 문항 하루 3번">유형별 연습</SectionTitle>
      <div className="grid grid-cols-4 gap-2.5">
        {TYPES.map((t) => (
          <button
            key={t}
            onClick={() => setNotice(true)}
            className={`${card} relative flex aspect-square flex-col items-center justify-center gap-1`}
          >
            <span className="grid h-[30px] w-[30px] place-items-center rounded-full bg-mint text-[13px] font-black text-sage">
              {t.slice(0, 1)}
            </span>
            <b className="text-xs">{t}</b>
            {t === WEAK && (
              <em className="absolute -right-1 -top-1.5 rounded-full bg-sage px-1.5 py-0.5 text-[9.5px] font-black not-italic text-white">
                약한 유형
              </em>
            )}
          </button>
        ))}
      </div>
      {notice && <p className="mt-2 text-center text-xs text-muted">시연 버전에서는 오늘의 연습만 할 수 있어요</p>}

      <SectionTitle hint="실제 시험 순서와 규칙 그대로">실전 모의고사</SectionTitle>
      <Link to="/mock/ready" className={`${card} flex items-center justify-between px-4 py-3.5`}>
        <div>
          <b className="text-[17px]">실전 모의고사 시작</b>
          <p className="my-0.5 text-xs text-muted">자기소개 → 콤보 → 돌발 → 롤플레이 → 비교</p>
          <em className="text-[11.5px] font-bold not-italic text-sage">지난 응시 11월 2일 · 예상 IM3</em>
        </div>
        <i className="text-xl not-italic">→</i>
      </Link>
    </section>
  )
}
