// 기록 탭: 연습 기록은 실제 데이터, 모의고사 항목과 예상 수준 그래프는 아직 고정 예시
import { useState } from 'react'
import { Link } from 'react-router'
import type { RecordItem } from '@/api/types'
import { Chip, PageHeader } from '@/components/Page'
import { card } from '@/components/ui'
import { useRecords } from '@/features/practice/api'
import { dayLabel } from '@/lib/date'

const LEVELS = ['IL', 'IM1', 'IM2', 'IM3', 'IH'] // 아래에서 위로
const TREND = [
  { date: '10.14', level: 0 },
  { date: '10.21', level: 1 },
  { date: '10.31', level: 2 },
  { date: '11.02', level: 3 },
]
const y = (level: number) => 100 - level * 22
const x = (i: number) => 30 + i * 80

// ponytail: 모의고사 실제 진행이 생기기 전까지 고정 예시
const MOCK_DAYS = [
  { label: '11월 2일 (월)', title: '4회차 · 예상 IM3', note: '필러가 아직 많아요 · 15문항' },
  { label: '10월 31일 (토)', title: '3회차 · 예상 IM2', note: '머뭇거림 3회' },
]

const KIND: Record<string, string> = { today: '오늘의 연습', type: '유형별', retry: '다시 해보기' }
const FILTERS = ['전체', '모의고사', '오늘의 연습', '유형별'] as const
type Filter = (typeof FILTERS)[number]

const matches = (r: RecordItem, f: Filter) =>
  f === '전체' || (f === '오늘의 연습' && r.mode === 'today') || (f === '유형별' && r.mode !== 'today')

function groupByDay(items: RecordItem[]): [string, RecordItem[]][] {
  const days = new Map<string, RecordItem[]>()
  for (const r of items) days.set(r.local_date, [...(days.get(r.local_date) ?? []), r])
  return [...days]
}

const rowClass = `${card} mb-2.5 grid grid-cols-[auto_1fr] items-center gap-x-2.5 gap-y-0.5 px-3.5 py-3`
const tagClass = 'row-span-2 whitespace-nowrap rounded-[10px] bg-soft px-2 py-1.5 text-center text-[10.5px] font-black leading-tight'

export default function RecordsPage() {
  const { data = [], isPending } = useRecords()
  const [filter, setFilter] = useState<Filter>('전체')
  const days = groupByDay(data.filter((r) => matches(r, filter)))
  const showMock = filter === '전체' || filter === '모의고사'

  return (
    <section>
      <PageHeader title="기록" back={false} />
      <TrendChart />

      <div className="my-3 flex gap-2 overflow-x-auto px-0.5 py-1">
        {FILTERS.map((f) => (
          <button key={f} onClick={() => setFilter(f)}>
            <Chip on={f === filter}>{f}</Chip>
          </button>
        ))}
      </div>

      {isPending && <p className="p-6 text-center text-sm text-muted">불러오는 중…</p>}
      {!isPending && filter !== '모의고사' && days.length === 0 && (
        <p className="py-6 text-center text-sm text-muted">아직 연습 기록이 없어요. 오늘의 연습부터 해 볼까요?</p>
      )}

      {filter !== '모의고사' &&
        days.map(([day, items]) => (
          <div key={day}>
            <p className="mx-0.5 mb-2 mt-4 text-xs font-bold text-muted">{dayLabel(day)}</p>
            {items.map((r) => (
              <Link key={r.attempt_id} to={`/result/${r.attempt_id}`} className={rowClass}>
                <span className={`${tagClass} text-good`}>{KIND[r.mode] ?? '연습'}</span>
                <b className="text-sm">
                  {r.question_topic} · {r.question_type}
                  {r.attempt_no > 1 && <small className="ml-1.5 text-[11px] font-bold text-muted">{r.attempt_no}번째</small>}
                </b>
                <em className="line-clamp-1 text-[11.5px] not-italic text-muted">{r.note}</em>
              </Link>
            ))}
          </div>
        ))}

      {showMock &&
        MOCK_DAYS.map((m) => (
          <div key={m.label}>
            <p className="mx-0.5 mb-2 mt-4 text-xs font-bold text-muted">{m.label}</p>
            <Link to="/records/mock" className={rowClass}>
              <span className={`${tagClass} text-sage`}>모의고사</span>
              <b className="text-sm">{m.title}</b>
              <em className="text-[11.5px] not-italic text-muted">{m.note}</em>
            </Link>
          </div>
        ))}
    </section>
  )
}

function TrendChart() {
  return (
    <div className={`${card} px-4 py-3.5`}>
      <p className="text-xs text-muted">
        예상 수준 변화 <small>(실전 모의고사)</small>
      </p>
      <svg className="mt-1.5 h-auto w-full" viewBox="0 0 310 128" fontFamily="Nunito" aria-label="예상 수준이 IL에서 IM3까지 올랐어요">
        {LEVELS.map((l, i) => (
          <g key={l}>
            <text x="2" y={y(i) + 4} fontSize="9" fill="#7F8C88">
              {l}
            </text>
            <path d={`M24 ${y(i)} H300`} stroke="#E6ECE9" strokeDasharray="3 4" />
          </g>
        ))}
        <path
          d={TREND.map((p, i) => `${i ? 'L' : 'M'}${x(i)} ${y(p.level)}`).join(' ')}
          stroke="#2F6A68"
          strokeWidth="3"
          fill="none"
          strokeLinecap="round"
        />
        {TREND.map((p, i) => (
          <g key={p.date}>
            <circle cx={x(i)} cy={y(p.level)} r="6" fill="#2F6A68" stroke="#F5F8F6" strokeWidth="3" />
            <text x={x(i)} y="122" textAnchor="middle" fontSize="9" fill="#7F8C88">
              {p.date}
            </text>
          </g>
        ))}
      </svg>
    </div>
  )
}
