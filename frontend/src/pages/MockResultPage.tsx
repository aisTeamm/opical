// 모의고사 결과 (시연용 고정 데이터: 4회차)
import { Chip, PageHeader, QuestionList, SectionTitle } from '@/components/Page'
import { card } from '@/components/ui'
import { MOCK_QUESTIONS } from '@/features/demo/data'

// 근거 지표: 목표(IH) 기준 범위(band)와 내 값(knob) 위치, %
const METRICS = [
  { label: '말하기 속도', value: '118', unit: 'WPM', ok: true, band: [40, 32], knob: 54 },
  { label: '필러', value: '9', unit: '회', ok: false, band: [0, 36], knob: 70 },
  { label: '3초+ 머뭇거림', value: '3', unit: '회', ok: false, band: [0, 40], knob: 60 },
  { label: '어휘 다양도', value: '0.71', unit: '', ok: true, band: [58, 42], knob: 68 },
] as const

const COACHING = [
  <>답변 첫 3초에 um 대신 <b className="text-sage">Well, actually…</b>로 시작해 보세요.</>,
  <>경험 문항에 <b className="text-sage">first → then → finally</b>를 넣어 보세요.</>,
]

export default function MockResultPage() {
  return (
    <section>
      <PageHeader title="모의고사 결과" right={<Chip>4회차 · 11.02</Chip>} />
      <div className={`${card} px-4 py-3.5 text-center`}>
        <p className="text-xs text-muted">예상 수준</p>
        <b className="block font-num text-[64px] font-black leading-none text-sage">IM3</b>
        <span className="my-1.5 inline-block text-[12.5px] font-bold text-[#3e8a6e]">▲ 지난 회차 IM2</span>
        <p className="text-[11.5px] text-muted">목표 IH까지 한 단계 · 예상 수준은 실제 등급과 다를 수 있어요</p>
      </div>

      <SectionTitle hint="IH 기준 범위와 비교">근거 지표</SectionTitle>
      <div className={`${card} px-4 py-3.5`}>
        {METRICS.map((m) => (
          <div key={m.label} className="mb-4">
            <div className="flex items-baseline justify-between text-[13.5px] font-bold">
              <span>{m.label}</span>
              <b className={`font-num text-xl font-black ${m.ok ? 'text-[#3e8a6e]' : 'text-alert'}`}>
                {m.value}
                <small className="text-[11px] text-muted"> {m.unit}</small>
              </b>
            </div>
            <div className="relative mt-2 h-3 rounded-full bg-soft">
              <span
                className="absolute bottom-[3px] top-[3px] rounded-full bg-[#d9eee6]"
                style={{ left: `${m.band[0]}%`, width: `${m.band[1]}%` }}
              />
              <span
                className="absolute top-1/2 grid h-[22px] w-[22px] -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full border border-line bg-paper"
                style={{ left: `${m.knob}%` }}
              >
                <i className={`h-2 w-2 rounded-full ${m.ok ? 'bg-good' : 'bg-sage-deep'}`} />
              </span>
            </div>
          </div>
        ))}
        <div className="grid grid-cols-3 border-t border-dashed border-line pt-3 text-center">
          {[
            ['82', '발음'],
            ['74', '유창성'],
            ['68', '운율'],
          ].map(([v, l]) => (
            <div key={l}>
              <b className="block font-num text-2xl font-black">{v}</b>
              <small className="text-[11px] text-muted">{l}</small>
            </div>
          ))}
        </div>
      </div>

      <SectionTitle>다음 연습 코칭</SectionTitle>
      {COACHING.map((c, i) => (
        <div key={i} className={`${card} mb-3.5 flex items-start gap-3 px-4 py-3.5 text-sm leading-relaxed`}>
          <span className="grid h-[26px] w-[26px] flex-none place-items-center rounded-full bg-sage text-xs font-black text-white">
            {i + 1}
          </span>
          <p>{c}</p>
        </div>
      ))}

      <SectionTitle>문항별 보기</SectionTitle>
      <QuestionList items={MOCK_QUESTIONS.filter((q) => [1, 4, 7, 11].includes(q.no))} />
    </section>
  )
}
