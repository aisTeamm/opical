// docs/API.md 응답 예시를 그대로 돌려주는 MSW 핸들러 (VITE_USE_MOCK=true)
import { http, HttpResponse } from 'msw'
import type { TokenResponse, UserMe } from '@/api/types'

const base = '/api/v1'

const me: UserMe = {
  id: 'u_9f1c',
  email: 'daeun@example.com',
  nickname: '다은',
  target_grade: 'IH',
  exam_date: '2026-12-20',
  onboarding_completed: true,
  survey_completed: true,
}

export const handlers = [
  http.post(`${base}/auth/refresh`, () =>
    HttpResponse.json<TokenResponse>({ access_token: 'mock-access', token_type: 'Bearer', expires_in: 1800 }),
  ),
  http.get(`${base}/users/me`, () => HttpResponse.json<UserMe>(me)),
]
