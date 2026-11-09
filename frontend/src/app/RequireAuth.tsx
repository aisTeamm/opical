import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuthStore } from '@/features/auth/store'

// 비로그인이면 /login으로, 온보딩을 안 마쳤으면 /onboarding으로
export function RequireAuth() {
  const status = useAuthStore((s) => s.status)
  const onboarded = useAuthStore((s) => s.user?.onboarded)
  const { pathname } = useLocation()

  if (status === 'restoring') {
    return <div className="flex min-h-dvh items-center justify-center text-muted">불러오는 중…</div>
  }
  if (status === 'guest') return <Navigate to="/login" replace />
  if (!onboarded && pathname !== '/onboarding') return <Navigate to="/onboarding" replace />
  return <Outlet />
}
