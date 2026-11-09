// 스터디 상세 (시연용 고정 데이터)
import { Avatar, Chip, MiniEgg, PageHeader, SectionTitle } from '@/components/Page'
import { card } from '@/components/ui'
import { MEMBERS } from '@/features/demo/data'

const FEED = [
  { name: '픽알', when: '방금', text: '오늘의 연습 · 카페 묘사로 알을 놓았어요', shared: '1:24', comments: 2 },
  { name: '기정', when: '1시간 전', text: '실전 모의고사 4회차를 마쳤어요', comments: 5 },
  { name: '지원', when: '오늘 아침', text: '유형별 연습 · 묘사로 알을 놓았어요', shared: '0:58', comments: 0 },
]

export default function StudyDetailPage() {
  return (
    <section>
      <PageHeader title="IH 정복반" right={<Chip>6명</Chip>} />
      <div className={`${card} px-4 py-3.5`}>
        <div className="mb-1.5 flex items-center justify-between">
          <b className="text-[17px]">이번 주 알</b>
          <span className="text-[11.5px] text-muted">주 4일 목표</span>
        </div>
        {MEMBERS.map(([name, eggs, today]) => (
          <div
            key={name}
            className="grid grid-cols-[32px_46px_1fr_auto] items-center gap-2 border-b border-dashed border-line py-2 last:border-0"
          >
            <Avatar name={name} />
            <b className="text-[13.5px]">{name}</b>
            <span className="flex gap-[3px]">
              {Array.from({ length: eggs }, (_, i) => (
                <MiniEgg key={i} size={14} />
              ))}
            </span>
            {today && <em className="text-[11px] font-bold not-italic text-[#3e8a6e]">오늘 ✓</em>}
          </div>
        ))}
      </div>

      <SectionTitle>인증 피드</SectionTitle>
      {FEED.map((f) => (
        <div key={f.name + f.when} className={`${card} mb-3.5 px-4 py-3.5`}>
          <div className="mb-1.5 flex items-center gap-2">
            <Avatar name={f.name} />
            <b>{f.name}</b>
            <span className="ml-auto text-[11.5px] text-muted">{f.when}</span>
          </div>
          <p className="text-[13.5px]">{f.text}</p>
          {f.shared && (
            <div className="mt-2.5 flex items-center gap-2.5 rounded-2xl bg-soft p-2 text-[12.5px]">
              <span className={`${card} grid h-8 w-8 place-items-center rounded-full! text-xs text-sage`}>▶</span>
              <span>공유한 답변 · {f.shared}</span>
            </div>
          )}
          <p className="mt-2 text-xs text-muted">💬 댓글 {f.comments}</p>
        </div>
      ))}
      <div className="mt-1 rounded-2xl bg-soft px-4 py-3.5 text-[13px] text-faint">댓글 남기기…</div>
    </section>
  )
}
