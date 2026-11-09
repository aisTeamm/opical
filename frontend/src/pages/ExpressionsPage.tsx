// 표현 모음 (시연용 고정 데이터)
import { ChipGroup, PageHeader } from '@/components/Page'
import { card } from '@/components/ui'

const EXPRESSIONS = [
  { date: '11.02 · 롤플레이', text: 'Excuse me, could you tell me…', meaning: '정중하게 질문을 시작할 때', used: true },
  { date: '11.01 · 롤플레이', text: 'I was wondering if…', meaning: '부드럽게 부탁할 때', used: true },
  { date: '10.31 · 시간 벌기', text: 'Well, let me think…', meaning: '생각할 시간이 필요할 때', used: true },
  { date: '10.30 · 묘사', text: 'What stands out the most is…', meaning: '가장 인상적인 점을 말할 때', used: false },
  { date: '10.29 · 경험', text: 'It all started when…', meaning: '경험 이야기를 시작할 때', used: false },
]

export default function ExpressionsPage() {
  return (
    <section>
      <PageHeader title="표현 모음" />
      <ChipGroup items={['전체', '롤플레이', '묘사', '경험', '시간 벌기']} />
      {EXPRESSIONS.map((e) => (
        <div key={e.text} className={`${card} relative mb-3.5 flex items-center justify-between gap-2.5 px-4 py-3.5`}>
          <div>
            <small className="text-[10.5px] font-bold text-muted">{e.date}</small>
            <b className="block font-num text-base font-black">{e.text}</b>
            <p className="text-xs text-muted">{e.meaning}</p>
          </div>
          <span className={`${card} grid h-[34px] w-[34px] flex-none place-items-center rounded-full! text-xs text-sage`}>
            ▶
          </span>
          {e.used && (
            <em className="absolute right-[62px] top-3 text-[10px] font-bold not-italic text-[#3e8a6e]">써 봤어요</em>
          )}
        </div>
      ))}
    </section>
  )
}
