// 기록 · 문항 상세 (시연용 고정 데이터: 롤플레이 3번 시도)
import { Chip, PageHeader, SectionTitle } from '@/components/Page'
import { card, smallBtn } from '@/components/ui'

const WAVE = [30, 60, 45, 80, 50, 70, 35, 90, 55, 40, 75, 60, 30, 85, 45, 65, 50, 40, 70, 35]

export default function RecordDetailPage() {
  return (
    <section>
      <PageHeader title="롤플레이 · 카페 예약" right={<Chip>11.01</Chip>} />
      <div className="mb-3.5 rounded-xl bg-soft px-4 py-3.5">
        <p className="text-[11.5px] text-muted">질문</p>
        <p className="text-sm leading-relaxed">
          Call the café and ask three or four questions to reserve a table for a group.
        </p>
      </div>
      <div className={`${card} flex items-center gap-3 px-4 py-3.5`}>
        <button aria-label="내 녹음 듣기" className={`${card} h-[42px] w-[42px] rounded-full! text-sage`}>
          ▶
        </button>
        <div className="flex h-9 flex-1 items-center gap-[3px]" aria-hidden>
          {WAVE.map((h, i) => (
            <i key={i} className="flex-1 rounded-[3px] bg-[#d9a877]" style={{ height: `${h}%` }} />
          ))}
        </div>
        <span className="font-num text-[13px] font-black">1:18</span>
      </div>

      <SectionTitle hint="받아 적힌 텍스트 기준">내 답변</SectionTitle>
      <div className="rounded-xl bg-soft px-4 py-3.5 text-[14.5px] leading-[1.9]">
        Hello, I&apos;d like to reserve a table for six people this Saturday. Could you tell me if you have a
        private room? <span className="text-faint">um</span> Also, I was wondering if we can bring a cake.
      </div>

      <SectionTitle>피드백</SectionTitle>
      <div className={`${card} flex items-start gap-3 px-4 py-3.5 text-sm leading-relaxed`}>
        <span className="grid h-[26px] w-[26px] flex-none place-items-center rounded-full bg-sage text-xs font-black text-white">
          ✓
        </span>
        <p>“Also, I was wondering…”로 자연스럽게 이어 갔어요. 필러가 첫 시도보다 줄었어요.</p>
      </div>

      <details className={`${card} mt-3.5 px-4 py-3.5`}>
        <summary className="flex cursor-pointer list-none justify-between text-sm font-black">
          이전 시도 2개 <small className="text-[11.5px] font-normal text-muted">필러 4 → 2 → 1</small>
        </summary>
        {[
          ['2번째 시도', '필러 2 · 1:05'],
          ['1번째 시도', '필러 4 · 0:52'],
        ].map(([title, note]) => (
          <div key={title} className="grid grid-cols-[1fr_auto_44px] items-center gap-2 py-2 text-[13px]">
            <b>{title}</b>
            <span className="text-xs text-muted">{note}</span>
            <button className={smallBtn}>▶</button>
          </div>
        ))}
      </details>

      <SectionTitle>메모</SectionTitle>
      <textarea
        className="min-h-[90px] w-full resize-y rounded-xl bg-soft p-3.5 text-[13.5px]"
        placeholder="이 문항에 대한 메모를 남겨 보세요"
        defaultValue="케이크 반입 질문은 ‘Is it okay if…’로도 해 보기"
      />
    </section>
  )
}
