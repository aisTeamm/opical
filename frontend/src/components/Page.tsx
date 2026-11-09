// 여러 화면이 같이 쓰는 조각: 머리말, 섹션 제목, 칩, 작은 알
import { useState, type ReactNode } from 'react'
import { Link, useNavigate } from 'react-router'
import { card } from '@/components/ui'
import type { MOCK_QUESTIONS } from '@/features/demo/data'

/** 둥근 뒤로 버튼. 글자(‹) 대신 SVG라 기준선과 상관없이 정가운데에 놓인다 */
export function BackButton({ onClick, label = '뒤로' }: { onClick: () => void; label?: string }) {
  return (
    <button
      onClick={onClick}
      aria-label={label}
      className={`${card} grid h-[38px] w-[38px] flex-none place-items-center rounded-full! text-ink`}
    >
      <svg viewBox="0 0 24 24" className="h-[18px] w-[18px]" aria-hidden>
        <path d="M15.5 5l-7 7 7 7" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </button>
  )
}

export function PageHeader({ title, back = true, right }: { title: ReactNode; back?: boolean; right?: ReactNode }) {
  const navigate = useNavigate()
  // 주소를 바로 열어 들어온 경우(앞 기록 없음)에는 홈으로
  const goBack = () => ((window.history.state?.idx ?? 0) > 0 ? navigate(-1) : navigate('/'))
  return (
    <header className="mb-3.5 flex min-h-10 items-center gap-2.5">
      {back && (
        <BackButton onClick={goBack} />
      )}
      <b className="text-[19px] font-black">{title}</b>
      {right && <span className="ml-auto">{right}</span>}
    </header>
  )
}

export function SectionTitle({ children, hint }: { children: ReactNode; hint?: string }) {
  return (
    <p className="mx-0.5 mb-2.5 mt-5 flex items-baseline justify-between gap-2 text-[15px] font-black">
      {children}
      {hint && <small className="text-right text-[11px] font-normal text-muted">{hint}</small>}
    </p>
  )
}

export function Chip({ on = false, children }: { on?: boolean; children: ReactNode }) {
  return (
    <span
      className={`inline-block whitespace-nowrap rounded-full px-3 py-1.5 text-xs font-bold ${
        on ? 'bg-sage text-white' : 'bg-soft'
      }`}
    >
      {children}
    </span>
  )
}

/** 하나만 고르는 칩 묶음 (시연 화면이라 고른 값은 화면 안에서만 바뀐다) */
export function ChipGroup({ items, initial = 0, wrap = false }: { items: string[]; initial?: number; wrap?: boolean }) {
  const [on, setOn] = useState(initial)
  return (
    <div className={`my-3 flex gap-2 px-0.5 py-1 ${wrap ? 'flex-wrap' : 'overflow-x-auto'}`}>
      {items.map((label, i) => (
        <button key={label} onClick={() => setOn(i)}>
          <Chip on={i === on}>{label}</Chip>
        </button>
      ))}
    </div>
  )
}

export function MiniEgg({ size = 11 }: { size?: number }) {
  return (
    <svg viewBox="0 0 100 120" style={{ width: size, height: size * 1.2 }} aria-hidden>
      <path d="M50 5C77 5 94 50 94 74C94 100 74 116 50 116C26 116 6 100 6 74C6 50 23 5 50 5Z" fill="#F2DDBF" stroke="#D3AF7F" strokeWidth="7" />
      <ellipse cx="32" cy="34" rx="8" ry="15" fill="#fff" opacity=".8" transform="rotate(22 32 34)" />
    </svg>
  )
}

export function Avatar({ name, big = false }: { name: string; big?: boolean }) {
  return (
    <span
      className={`grid flex-none place-items-center rounded-full border border-line bg-white font-black text-sage ${
        big ? 'h-11 w-11' : 'h-8 w-8 text-[13px]'
      }`}
    >
      {name.slice(0, 1)}
    </span>
  )
}

/** 모의고사 문항 목록 (시연용: 모두 같은 문항 상세로 간다) */
export function QuestionList({ items }: { items: typeof MOCK_QUESTIONS }) {
  return (
    <div className="flex flex-col gap-2.5">
      {items.map((q) => (
        <Link
          key={q.no}
          to="/records/question"
          className={`${card} grid grid-cols-[auto_1fr] items-center gap-x-2.5 gap-y-0.5 px-3.5 py-3`}
        >
          <span className="row-span-2 grid h-[38px] w-[38px] place-items-center rounded-xl bg-soft font-num text-[13px] font-black text-sage">
            Q{q.no}
          </span>
          <b className="text-sm">{q.title}</b>
          <em className="text-[11.5px] not-italic text-muted">{q.note}</em>
        </Link>
      ))}
    </div>
  )
}
