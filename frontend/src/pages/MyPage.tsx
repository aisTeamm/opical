// MY: 시험 카드 + 메뉴 + 내 공간 그림 (판·선반·닭장). 프로필·알은 실제 데이터
import { useState } from 'react'
import { Link } from 'react-router'
import { EggShape } from '@/components/Carton'
import { Nest } from '@/components/Nest'
import { card } from '@/components/ui'
import { useAuthStore } from '@/features/auth/store'
import { useCarton, useProfile } from '@/features/practice/api'
import { dday, koreanDate } from '@/lib/date'

const MENU = [
  ['내 정보', '/me/info'],
  ['표현 모음', '/expressions'],
  ['설정', '/me/settings'],
] as const

export default function MyPage() {
  const name = useAuthStore((s) => s.user?.name ?? '')
  const { data: profile } = useProfile()
  const [now] = useState(() => new Date())
  const { data: carton } = useCarton()

  return (
    <section className="-mx-[22px] -mb-28 -mt-6 flex min-h-dvh flex-col">
      <div className="px-[22px] pt-6">
        <div className="mb-1.5 mt-1 flex items-start justify-between">
          <div>
            <p className="text-[11.5px] text-muted">MY</p>
            <b className="text-2xl">{name}님</b>
            <p className="mt-0.5 text-[11.5px] text-muted">{profile ? `목표 ${profile.target_level}` : ''}</p>
          </div>
          <ExamCard examDate={profile?.exam_date ?? null} now={now} />
        </div>
        <div className="mb-3 grid grid-cols-3 gap-3">
          {MENU.map(([label, to]) => (
            <Link key={to} to={to} className={`${card} px-1.5 py-3.5 text-center text-[12.5px] font-bold`}>
              {label}
            </Link>
          ))}
        </div>
      </div>
      <Link to="/me/carton" className="relative mx-3 flex-1 overflow-hidden rounded-t-2xl border border-b-0 border-line">
        <Space eggs={carton?.eggs.length ?? 0} shelf={carton?.shelf.length ?? 0} />
        <span className={`${card} absolute left-4 top-3.5 rounded-full! px-3 py-1.5 text-xs font-bold text-sage`}>
          작은 닭장
        </span>
      </Link>
    </section>
  )
}

function ExamCard({ examDate, now }: { examDate: string | null; now: Date }) {
  if (!examDate) {
    return (
      <Link to="/onboarding" className="flex flex-col py-1 text-right">
        <small className="text-[10.5px] font-bold text-muted">시험 날짜</small>
        <b className="text-[15px] font-black text-sage">등록하기 +</b>
      </Link>
    )
  }
  const d = dday(new Date(`${examDate}T00:00:00`), now)
  return (
    <div className="flex flex-col py-1 text-right">
      <small className="text-[10.5px] font-bold text-muted">다음 시험</small>
      <b className="text-[15px] font-black">{koreanDate(examDate)}</b>
      <em className="font-num text-[13px] font-black not-italic text-alert">
        {d > 0 ? `D-${d}` : d === 0 ? 'D-DAY' : '시험이 끝났어요'}
      </em>
    </div>
  )
}

function Space({ eggs, shelf }: { eggs: number; shelf: number }) {
  return (
    <svg className="absolute inset-0 h-full w-full saturate-[.88]" viewBox="0 0 340 600" preserveAspectRatio="xMidYMax slice" aria-hidden>
      <defs>
        <linearGradient id="skyg" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#CFE6F0" />
          <stop offset="1" stopColor="#EEF3E6" />
        </linearGradient>
        <radialGradient id="hill" cx="40%" cy="20%" r="90%">
          <stop offset="0" stopColor="#CFE4C2" />
          <stop offset="1" stopColor="#9BC28A" />
        </radialGradient>
        <radialGradient id="grass" cx="50%" cy="0%" r="100%">
          <stop offset="0" stopColor="#B9D9A6" />
          <stop offset="1" stopColor="#8DB87A" />
        </radialGradient>
        <radialGradient id="wood" cx="35%" cy="25%" r="85%">
          <stop offset="0" stopColor="#F2C79B" />
          <stop offset="1" stopColor="#C48A58" />
        </radialGradient>
        <radialGradient id="roof" cx="35%" cy="25%" r="85%">
          <stop offset="0" stopColor="#F6A777" />
          <stop offset="1" stopColor="#D9692E" />
        </radialGradient>
      </defs>
      <rect width="340" height="600" fill="url(#skyg)" />
      <ellipse cx="70" cy="120" rx="34" ry="15" fill="#fff" />
      <ellipse cx="96" cy="112" rx="22" ry="15" fill="#fff" />
      <ellipse cx="250" cy="170" rx="24" ry="10" fill="#fff" opacity=".9" />
      <circle cx="276" cy="96" r="26" fill="#FFD27A" />
      <path d="M0 340 Q90 290 190 330 T340 312 V600 H0Z" fill="url(#hill)" />
      <path d="M0 392 Q170 370 340 392 V600 H0Z" fill="url(#grass)" />
      {/* 닭장 */}
      <rect x="30" y="250" width="124" height="104" rx="18" fill="url(#wood)" />
      <path d="M14 262 Q92 182 170 262 Q92 244 14 262Z" fill="url(#roof)" />
      <path d="M74 354 V308 Q92 284 110 308 V354Z" fill="#7E5634" />
      <circle cx="132" cy="284" r="10" fill="#FFE7A8" />
      <path d="M110 354 L146 380" stroke="#C48A58" strokeWidth="8" strokeLinecap="round" />
      {/* 선반: 다 찬 판 2개 + 빈자리 */}
      <rect x="208" y="292" width="118" height="10" rx="5" fill="#D9A877" />
      <rect x="208" y="340" width="118" height="10" rx="5" fill="#D9A877" />
      <rect x="212" y="292" width="9" height="92" rx="4.5" fill="url(#wood)" />
      <rect x="314" y="292" width="9" height="92" rx="4.5" fill="url(#wood)" />
      {/* 선반 자리 3개 (윗칸 2, 아랫칸 1): 다 찬 판은 묶은 판, 나머지는 빈자리 */}
      {[
        [222, 266],
        [272, 266],
        [222, 314],
      ].map(([x, y], i) =>
        i < shelf ? (
          <g key={i} transform={`translate(${x} ${y})`}>
            <rect width="44" height="26" rx="6" fill="url(#wood)" />
            <path d="M22 0 V26 M0 13 H44" stroke="#2B5D5C" strokeWidth="2.4" />
            <path d="M16 -4 Q22 2 28 -4" stroke="#2B5D5C" strokeWidth="2" fill="none" />
          </g>
        ) : (
          <rect key={i} x={x} y={y} width="44" height="26" rx="6" fill="none" stroke="#C9B49A" strokeWidth="2" strokeDasharray="4 4" />
        ),
      )}
      <text x="266" y="372" textAnchor="middle" fontFamily="Noto Sans KR" fontWeight="700" fontSize="10" fill="#7E5634">
        선반
      </text>
      {/* 지금 채우는 판 */}
      <g transform="translate(0,-58)">
        <ellipse cx="170" cy="560" rx="150" ry="12" fill="#5B7A4A" opacity=".18" />
        <rect x="24" y="460" width="112" height="70" rx="10" fill="url(#wood)" />
        <rect x="30" y="466" width="100" height="60" rx="8" fill="#E6ECE9" />
        {Array.from({ length: 30 }, (_, i) => {
          const cx = 44 + (i % 6) * 15
          const cy = 480 + Math.floor(i / 6) * 11
          return (
            <g key={i}>
              <ellipse cx={cx} cy={cy} rx="6" ry="4" fill="#DCE4E0" />
              {i < eggs && <EggShape x={cx - 5} y={cy - 8} scale={0.1} />}
            </g>
          )
        })}
        <rect x="34" y="530" width="10" height="20" rx="4" fill="#C48A58" />
        <rect x="116" y="530" width="10" height="20" rx="4" fill="#C48A58" />
        <rect x="28" y="436" width="104" height="24" rx="12" fill="#ffffff" opacity=".72" />
        <text x="80" y="452.5" textAnchor="middle" fontFamily="Noto Sans KR" fontWeight="700" fontSize="11" fill="#7E5634">
          판을 눌러 보세요
        </text>
        <g transform="translate(132 440) scale(.78)">
          <Nest egg="shown" className="" width={160} height={150} />
        </g>
        <circle cx="300" cy="470" r="10" fill="#F4A08A" />
        <circle cx="310" cy="460" r="8" fill="#F7B9A6" />
        <circle cx="160" cy="560" r="8" fill="#FFD27A" />
        <path d="M260 520 q4 -14 8 0 q4 -12 8 0" stroke="#6E9A5B" strokeWidth="3" fill="none" strokeLinecap="round" />
      </g>
    </svg>
  )
}
