// fetch 래퍼: JWT를 Authorization 헤더에 붙이고, 에러를 ApiError로 바꾼다.
// 401이면 로그인이 풀린 것으로 보고 onAuthFailure를 부른다 (refresh 없음).
import type { ErrorResponse } from '@/api/types'

export const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '/api/v1'
const TIMEOUT_MS = 20_000

export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details: Record<string, unknown> | null

  constructor(status: number, code: string, message: string, details: Record<string, unknown> | null = null) {
    super(message)
    this.status = status
    this.code = code
    this.details = details
  }
}

interface AuthHooks {
  getToken: () => string | null
  onAuthFailure: () => void
}

let hooks: AuthHooks = { getToken: () => null, onAuthFailure: () => undefined }

export function configureHttp(h: AuthHooks): void {
  hooks = h
}

async function toApiError(res: Response): Promise<ApiError> {
  try {
    const body = (await res.json()) as ErrorResponse
    return new ApiError(res.status, body.error.code, body.error.message, body.error.details ?? null)
  } catch {
    return new ApiError(res.status, 'INTERNAL_ERROR', res.statusText)
  }
}

export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  if (init.body !== undefined && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
  const token = hooks.getToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)

  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
    signal: init.signal ?? AbortSignal.timeout(TIMEOUT_MS),
  })
  if (!res.ok) {
    if (res.status === 401) hooks.onAuthFailure()
    throw await toApiError(res)
  }
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}
