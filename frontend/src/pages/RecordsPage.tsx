// 기록 탭 (시연용 고정 데이터)
import { Link } from 'react-router'
import { ChipGroup, PageHeader } from '@/components/Page'
import { card } from '@/components/ui'

const LEVELS = ['IL', 'IM1', 'IM2', 'IM3', 'IH'] // 아래에서 위로
const TREND = [
  { date: '10.14', level: 0 },
  { date: '10.21', level: 1 },
  { date: '10.31', level: 2 },
  { date: '11.02', level: 3 },
]
const y = (level: number) => 100 - level * 22
const x = (i: number) => 30 + i * 80

const DAYS = [
  {
    label: '11월 2일 (월)',
    items: [
      { kind: '모의고사', title: '4회차 · 예상 IM3', note: '필러가 아직 많아요 · 15문항', to: '/records/mock' },
      { kind: '오늘의 연습', title: '카페 · 묘사', note: 'wooden tables · 첫마디 um 줄이기', to: '/records/question' },
    ],
  },
  {
    label: '11월 1일 (일)',
    items: [{ kind: '유형별', title: '롤플레이 · 카페 예약', note: '3번 시도 · 필러 4 → 1', to: '/records/question' }],
  },
  {
    label: '10월 31일 (토)',
    items: [
      { kind: '모의고사', title: '3회차 · 예상 IM2', note: '머뭇거림 3회', to: '/records/mock' },
      { kind: '오늘의 연습', title: '묘사 · 우리 동네', note: '형용사를 더 다양하게', to: '/records/question' },
    ],
  },
]

export default function RecordsPage() {
  return (
    <section>
      <PageHeader title="기록" back={false} />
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

      <ChipGroup items={['전체', '모의고사', '오늘의 연습', '유형별']} />

      {DAYS.map((d) => (
        <div key={d.label}>
          <p className="mx-0.5 mb-2 mt-4 text-xs font-bold text-muted">{d.label}</p>
          {d.items.map((it) => (
            <Link
              key={it.title}
              to={it.to}
              className={`${card} mb-2.5 grid grid-cols-[auto_1fr] items-center gap-x-2.5 gap-y-0.5 px-3.5 py-3`}
            >
              <span
                className={`row-span-2 whitespace-nowrap rounded-[10px] bg-soft px-2 py-1.5 text-center text-[10.5px] font-black leading-tight ${
                  it.kind === '모의고사' ? 'text-sage' : 'text-good'
                }`}
              >
                {it.kind}
              </span>
              <b className="text-sm">{it.title}</b>
              <em className="text-[11.5px] not-italic text-muted">{it.note}</em>
            </Link>
          ))}
        </div>
      ))}
    </section>
  )
}
