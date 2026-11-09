// authStore: 우리 JWT를 localStorage에 두고, 앱을 열 때 GET /me로 로그인 상태를 복구한다.
import { create } from 'zustand'
import type { AuthResponse, UserMe } from '@/api/types'
import { configureHttp, request } from '@/lib/http'

const TOKEN_KEY = 'opical_token'

// 저장소가 막힌 브라우저에서도 이번 탭 동안은 로그인이 유지되도록 메모리에도 둔다
let token: string | null = null
try {
  token = localStorage.getItem(TOKEN_KEY)
} catch {
  // 무시
}

function saveToken(value: string | null): void {
  token = value
  try {
    if (value) localStorage.setItem(TOKEN_KEY, value)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    // 무시
  }
}

type AuthStatus = 'restoring' | 'authenticated' | 'guest'

interface AuthState {
  status: AuthStatus
  user: UserMe | null
  login: (res: AuthResponse) => void
  logout: () => void
  restore: () => Promise<void>
  markOnboarded: () => void
}

export const useAuthStore = create<AuthState>((set, get) => ({
  status: 'restoring',
  user: null,
  login: (res) => {
    saveToken(res.access_token)
    set({ status: 'authenticated', user: res.user })
  },
  logout: () => {
    saveToken(null)
    set({ status: 'guest', user: null })
  },
  markOnboarded: () => {
    const user = get().user
    if (user) set({ user: { ...user, onboarded: true } })
  },
  restore: async () => {
    if (get().status === 'authenticated') return
    if (!token) {
      set({ status: 'guest' })
      return
    }
    try {
      set({ status: 'authenticated', user: await request<UserMe>('/me') })
    } catch {
      get().logout()
    }
  },
}))

configureHttp({
  getToken: () => token,
  onAuthFailure: () => useAuthStore.getState().logout(),
})
