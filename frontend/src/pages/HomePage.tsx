// 홈: 둥지와 다이얼(판 30칸). 오늘 처음 알이 놓인 뒤 처음 들어오면 알이 떨어진다.
import { useState } from 'react'
import { Link } from 'react-router'
import { Nest } from '@/components/Nest'
import { card } from '@/components/ui'
import { useAuthStore } from '@/features/auth/store'
import { useHome, useTodayQuestion } from '@/features/practice/api'

const dayLabel = new Intl.DateTimeFormat('ko-KR', { month: 'long', day: 'numeric', weekday: 'long' })

export default function HomePage() {
  const name = useAuthStore((s) => s.user?.name ?? '')
  const { data: home } = useHome()
  const { data: q } = useTodayQuestion()
  const [today] = useState(() => dayLabel.format(new Date()))
  const egg = !home?.egg_today ? 'none' : home.egg_new ? 'drop' : 'shown'

  return (
    <section>
      <div className="mb-1.5 mt-1 flex items-center gap-3">
        <div className="grid h-11 w-11 place-items-center rounded-full bg-sage font-black text-white">
          {name.slice(0, 1)}
        </div>
        <div>
          <p className="text-[11.5px] text-muted">{today}</p>
          <b className="text-[17px]">안녕, {name}님</b>
        </div>
      </div>

      <div className="relative mt-1 grid h-[236px] place-items-center overflow-hidden rounded-2xl border border-line">
        <Meadow />
        <div className="dial" style={{ '--n': home?.carton_count ?? 0 } as React.CSSProperties}>
          <div className="dial-in">
            <Nest egg={egg} className="mt-2 h-[148px] w-[158px]" />
          </div>
        </div>
      </div>
      <p className={`mt-3 text-center text-[15px] font-bold ${home?.egg_today ? 'text-sage' : ''}`}>
        {home?.egg_today ? '오늘의 알을 놓았어요' : '오늘의 알을 놓아볼까요?'}
      </p>
      {home?.carton_full && (
        <Link to="/me" className={`${card} mt-2.5 block px-4 py-3 text-center text-[13px] font-black text-sage`}>
          한 판이 다 찼어요 · 내 공간에서 보기 →
        </Link>
      )}

      <Link
        to="/practice/run"
        className="my-3 flex items-center justify-between rounded-xl bg-sage py-4 pl-5 pr-4 text-white"
      >
        <span>
          <small className="block text-xs font-bold opacity-85">
            {home?.egg_today ? '한 문항 더 해볼까요?' : '오늘의 연습'}
          </small>
          <b className="my-0.5 block text-[21px] font-black">{q ? `${q.topic} · ${q.type}` : '…'}</b>
          <em className="text-[11.5px] not-italic opacity-85">앱이 골랐어요 · 약 3분</em>
        </span>
        <i className="grid h-[46px] w-[46px] place-items-center rounded-full bg-white/15 text-xl not-italic">→</i>
      </Link>

      <div className="grid grid-cols-2 gap-3">
        <Link to="/practice" className={`${card} flex flex-col gap-0.5 p-3.5`}>
          <small className="text-[11.5px] font-bold text-sage">유형별 연습</small>
          <b className="text-base font-black">골라서 반복</b>
          <em className="text-[11px] not-italic text-muted">약한 유형 · 롤플레이</em>
        </Link>
        <Link to="/mock/ready" className={`${card} flex flex-col gap-0.5 p-3.5`}>
          <small className="text-[11.5px] font-bold text-sage">실전 모의고사</small>
          <b className="text-base font-black">15문항 · 40분</b>
          <em className="text-[11px] not-italic text-muted">실제 시험 순서 그대로</em>
        </Link>
      </div>

      <div className="mt-4 rounded-xl bg-soft px-4 py-3.5">
        <small className="text-[11.5px] font-bold text-sage">오늘의 표현</small>
        <b className="my-0.5 block font-num text-xl font-black">Well, let me see…</b>
        <p className="text-xs text-muted">답변 첫마디에 um 대신 생각할 시간을 벌 때</p>
        <q className="mt-1.5 block text-[12.5px] italic leading-normal [quotes:none]">
          Well, let me see… There&apos;s a small café near my school.
        </q>
      </div>
    </section>
  )
}

// 프로토타입의 들판 배경 (꽃 점은 일부만 옮겼다)
const FLOWERS: [number, number, string][] = [
  [107, 163, '#F6B7C3'], [271, 158, '#fff'], [71, 157, '#fff'], [30, 187, '#F6B7C3'], [313, 204, '#F6B7C3'],
  [190, 184, '#F6B7C3'], [39, 177, '#fff'], [164, 196, '#E9A0B4'], [231, 171, '#fff'], [252, 199, '#F7E08A'],
  [112, 180, '#E9A0B4'], [94, 183, '#F6B7C3'], [310, 181, '#E9A0B4'], [148, 197, '#E9A0B4'], [285, 174, '#F7E08A'],
  [228, 194, '#F6B7C3'], [151, 225, '#fff'], [66, 192, '#F6B7C3'], [316, 188, '#F7E08A'], [138, 161, '#F7E08A'],
]

function Meadow() {
  return (
    <svg className="absolute inset-0 h-full w-full" viewBox="0 0 330 250" preserveAspectRatio="xMidYMid slice" aria-hidden>
      <defs>
        <linearGradient id="msky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#D3E9E7" />
          <stop offset=".55" stopColor="#EEF3E6" />
          <stop offset="1" stopColor="#F4F1DF" />
        </linearGradient>
        <filter id="mb">
          <feGaussianBlur stdDeviation="3" />
        </filter>
        <filter id="mb2">
          <feGaussianBlur stdDeviation=".7" />
        </filter>
      </defs>
      <rect width="330" height="250" fill="url(#msky)" />
      <g filter="url(#mb)">
        <ellipse cx="40" cy="120" rx="70" ry="34" fill="#B5D3BE" />
        <ellipse cx="290" cy="112" rx="80" ry="36" fill="#AFCFBA" />
        <ellipse cx="170" cy="128" rx="90" ry="22" fill="#C6DDC2" />
        <path d="M0 150 Q90 126 170 146 T330 140 V250 H0Z" fill="#BFDCAE" />
        <path d="M0 182 Q160 160 330 184 V250 H0Z" fill="#A9D297" />
        <path d="M150 146 Q160 146 168 146 Q190 200 232 250 H96 Q140 200 150 146Z" fill="#EDE3C6" />
      </g>
      <g filter="url(#mb2)">
        {FLOWERS.map(([cx, cy, fill]) => (
          <circle key={`${cx}-${cy}`} cx={cx} cy={cy} r="2.5" fill={fill} opacity=".9" />
        ))}
      </g>
    </svg>
  )
}
