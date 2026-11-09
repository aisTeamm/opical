// 표현 모음: 최근 14일 동안의 오늘의 표현, 답변에서 써 본 것은 "써 봤어요"
import { useState } from 'react'
import { PlayButton } from '@/components/Expression'
import { Chip, PageHeader } from '@/components/Page'
import { card } from '@/components/ui'
import { useExpressions } from '@/features/practice/api'
import { shortDate } from '@/lib/date'

export default function ExpressionsPage() {
  const { data = [], isPending } = useExpressions()
  const [filter, setFilter] = useState('전체')
  const types = ['전체', ...new Set(data.map((e) => e.type))]
  const shown = filter === '전체' ? data : data.filter((e) => e.type === filter)

  return (
    <section>
      <PageHeader title="표현 모음" />
      <div className="my-3 flex gap-2 overflow-x-auto px-0.5 py-1">
        {types.map((t) => (
          <button key={t} onClick={() => setFilter(t)}>
            <Chip on={t === filter}>{t}</Chip>
          </button>
        ))}
      </div>
      {isPending && <p className="p-6 text-center text-sm text-muted">불러오는 중…</p>}
      {shown.map((e) => (
        <div key={e.id} className={`${card} relative mb-3.5 flex items-center justify-between gap-2.5 px-4 py-3.5`}>
          <div>
            <small className="text-[10.5px] font-bold text-muted">
              {shortDate(e.date)} · {e.type}
            </small>
            <b className="block font-num text-base font-black">{e.text}…</b>
            <p className="text-xs text-muted">{e.meaning}</p>
          </div>
          <PlayButton url={e.audio_url} size={34} />
          {e.used && (
            <em className="absolute right-[62px] top-3 text-[10px] font-bold not-italic text-[#3e8a6e]">써 봤어요</em>
          )}
        </div>
      ))}
    </section>
  )
}
