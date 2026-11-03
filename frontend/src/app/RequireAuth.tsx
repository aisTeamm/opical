import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuthStore } from '@/features/auth/store'

// 라우트 가드 (UI_SPEC §1-1): 비로그인 → /login, 온보딩/설문 미완료 → 해당 화면
export function RequireAuth() {
  const { status, user } = useAuthStore()
  const location = useLocation()

  if (status === 'restoring') {
    return <div className="flex h-full items-center justify-center text-gray-500">불러오는 중…</div>
  }
  if (status === 'guest' || !user) {
    const redirect = encodeURIComponent(location.pathname + location.search)
    return <Navigate to={`/login?redirect=${redirect}`} replace />
  }
  if (!user.onboarding_completed && location.pathname !== '/onboarding') {
    return <Navigate to="/onboarding" replace />
  }
  if (user.onboarding_completed && !user.survey_completed && location.pathname !== '/survey') {
    return <Navigate to="/survey" replace />
  }
  return <Outlet />
}
