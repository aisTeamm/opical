import { Navigate, Outlet } from 'react-router'
import { useAuthStore } from '@/features/auth/store'

// 비로그인이면 /login으로. 온보딩은 1차 시연에서 뺐다.
export function RequireAuth() {
  const status = useAuthStore((s) => s.status)

  if (status === 'restoring') {
    return <div className="flex min-h-dvh items-center justify-center text-muted">불러오는 중…</div>
  }
  if (status === 'guest') return <Navigate to="/login" replace />
  return <Outlet />
}
