// 모의고사 안내. ponytail: 시연 버전에서는 15문항 진행 대신 지난 회차 결과로 간다
import { Link } from 'react-router'
import { PageHeader, SectionTitle } from '@/components/Page'
import { card, cta } from '@/components/ui'

const FLOW = ['자기소개', '콤보', '돌발', '롤플레이', '비교·이슈']
const RULES = [
  '질문은 소리로만 나와요 · 자막 없음',
  '다시듣기는 질문이 끝난 뒤 5초 안에 한 번만 (실제 시험 방식)',
  '녹음은 다시 할 수 없어요',
  '문항마다 뒤에서 바로 분석을 시작해요',
  '중간에 나가면 이어서 할 수 있어요',
]

export default function MockReadyPage() {
  return (
    <section>
      <PageHeader title="실전 모의고사" />
      <div className={`${card} px-4 py-3.5`}>
        <b className="text-[22px] font-black">15문항 · 약 40분</b>
        <p className="text-xs text-muted">실제 OPIc 순서 그대로 진행돼요</p>
        <div className="mt-2.5 flex flex-wrap items-center gap-1 text-xs text-muted">
          {FLOW.map((f, i) => (
            <span key={f} className="contents">
              {i > 0 && '→'}
              <span className="rounded-full bg-soft px-2 py-1 font-bold text-ink">{f}</span>
            </span>
          ))}
        </div>
      </div>

      <SectionTitle>실전 규칙</SectionTitle>
      <ul className="rounded-xl bg-soft px-[18px] py-3.5">
        {RULES.map((r) => (
          <li key={r} className="relative py-[5px] pl-[18px] text-[13.5px]">
            <span className="absolute left-0 top-3 h-[7px] w-[7px] rounded-full bg-sage-deep" />
            {r}
          </li>
        ))}
      </ul>
      <p className="mt-3 text-[11.5px] text-muted">출제 주제: 배경 설문에서 고른 여행·카페·운동 + 돌발 주제</p>
      <Link to="/mock/result" className={`${cta} mt-4`}>
        시작하기
      </Link>
    </section>
  )
}
