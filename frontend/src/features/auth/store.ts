// authStore (UI_SPEC §3): access token은 메모리에만. 저장소(localStorage 등) 사용 금지.
import { create } from 'zustand'
import type { UserMe } from '@/api/types'
import { configureHttp, refreshAccessToken, request } from '@/lib/http'

type AuthStatus = 'restoring' | 'authenticated' | 'guest'

interface AuthState {
  status: AuthStatus
  accessToken: string | null
  user: UserMe | null
  setSession: (accessToken: string, user: UserMe) => void
  clear: () => void
  /** 앱 시작·새로고침 시 refresh 쿠키로 로그인 상태 복구 */
  restore: () => Promise<void>
}

export const useAuthStore = create<AuthState>((set, get) => ({
  status: 'restoring',
  accessToken: null,
  user: null,
  setSession: (accessToken, user) => set({ status: 'authenticated', accessToken, user }),
  clear: () => set({ status: 'guest', accessToken: null, user: null }),
  restore: async () => {
    if (get().status === 'authenticated') return
    const token = await refreshAccessToken()
    if (!token) {
      get().clear()
      return
    }
    try {
      const user = await request<UserMe>('/users/me')
      get().setSession(token, user)
    } catch {
      get().clear()
    }
  },
}))

configureHttp({
  getAccessToken: () => useAuthStore.getState().accessToken,
  setAccessToken: (token) => useAuthStore.setState({ accessToken: token }),
  onAuthFailure: () => useAuthStore.getState().clear(),
})
