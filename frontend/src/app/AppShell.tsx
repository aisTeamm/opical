import { NavLink, Outlet } from 'react-router'

// UI_SPEC §0-1: PC 왼쪽 사이드바 / 모바일 하단 탭 (홈 · 연습 · 기록 · 스터디 · MY)
const TABS = [
  { to: '/', label: '홈', end: true },
  { to: '/practice', label: '연습' },
  { to: '/records', label: '기록' },
  { to: '/studies', label: '스터디' },
  { to: '/me', label: 'MY' },
] as const

const linkClass = ({ isActive }: { isActive: boolean }) =>
  isActive ? 'font-semibold text-brand-700' : 'text-gray-500 hover:text-gray-900'

export function AppShell() {
  return (
    <div className="min-h-full lg:flex">
      <aside className="hidden w-60 shrink-0 border-r border-gray-200 p-6 lg:block">
        <p className="mb-8 text-xl font-bold">오픽알</p>
        <nav className="flex flex-col gap-4">
          {TABS.map((t) => (
            <NavLink key={t.to} to={t.to} end={'end' in t} className={linkClass}>
              {t.label}
            </NavLink>
          ))}
        </nav>
      </aside>

      <main className="mx-auto w-full max-w-[960px] px-4 pb-20 pt-6 md:px-6 lg:pb-6">
        <Outlet />
      </main>

      <nav className="fixed inset-x-0 bottom-0 flex justify-around border-t border-gray-200 bg-white py-3 lg:hidden">
        {TABS.map((t) => (
          <NavLink key={t.to} to={t.to} end={'end' in t} className={linkClass}>
            {t.label}
          </NavLink>
        ))}
      </nav>
    </div>
  )
}
