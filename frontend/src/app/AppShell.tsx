import { NavLink, Outlet } from 'react-router'

// 하단 탭바 (홈 · 연습 · 기록 · 스터디 · MY). 문항 진행·분석 대기 화면은 탭바 없이 쓴다.
const TABS = [
  { to: '/', label: '홈', end: true },
  { to: '/practice', label: '연습' },
  { to: '/records', label: '기록' },
  { to: '/studies', label: '스터디' },
  { to: '/me', label: 'MY' },
] as const

const linkClass = ({ isActive }: { isActive: boolean }) =>
  `px-3 py-2 text-[13px] ${isActive ? 'font-black text-sage' : 'font-bold text-faint'}`

export function AppShell() {
  return (
    <div className="min-h-full">
      <main className="px-[22px] pb-28 pt-6">
        <Outlet />
      </main>
      <nav className="fixed bottom-0 left-1/2 flex w-full max-w-[430px] -translate-x-1/2 justify-around border-t border-line bg-white px-2 pb-5 pt-2.5">
        {TABS.map((t) => (
          <NavLink key={t.to} to={t.to} end={'end' in t} className={linkClass}>
            {t.label}
          </NavLink>
        ))}
      </nav>
    </div>
  )
}
