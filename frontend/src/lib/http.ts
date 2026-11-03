// fetch 래퍼 (API.md §1-1 프론트 토큰 흐름)
// - access token은 메모리(authStore)에만 둔다
// - 401 TOKEN_EXPIRED → refresh 1번(동시 요청은 하나로 합침) → 원래 요청 1번 재시도
import type { ErrorResponse, TokenResponse } from '@/api/types'

export const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '/api/v1'
const TIMEOUT_MS = 20_000 // Aurora 재개 지연(약 15초) 대비 (PRD D5)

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

interface TokenHooks {
  getAccessToken: () => string | null
  setAccessToken: (token: string | null) => void
  onAuthFailure: () => void
}

let hooks: TokenHooks = {
  getAccessToken: () => null,
  setAccessToken: () => undefined,
  onAuthFailure: () => undefined,
}

export function configureHttp(h: TokenHooks): void {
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

async function rawFetch(path: string, init: RequestInit = {}, withAuth = true): Promise<Response> {
  const headers = new Headers(init.headers)
  if (init.body !== undefined && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
  const token = withAuth ? hooks.getAccessToken() : null
  if (token) headers.set('Authorization', `Bearer ${token}`)
  return fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
    credentials: 'same-origin', // refresh 쿠키(opical_rt) 전송
    signal: init.signal ?? AbortSignal.timeout(TIMEOUT_MS),
  })
}

let refreshing: Promise<string | null> | null = null

/** refresh 쿠키로 access token 재발급. 동시에 여러 번 불려도 요청은 1번만 나간다. */
export function refreshAccessToken(): Promise<string | null> {
  refreshing ??= (async () => {
    try {
      const res = await rawFetch('/auth/refresh', { method: 'POST' }, false)
      if (!res.ok) return null
      const body = (await res.json()) as TokenResponse
      hooks.setAccessToken(body.access_token)
      return body.access_token
    } catch {
      return null
    } finally {
      refreshing = null
    }
  })()
  return refreshing
}

export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let res = await rawFetch(path, init)

  if (res.status === 401) {
    const err = await toApiError(res.clone())
    if (err.code === 'TOKEN_EXPIRED') {
      const token = await refreshAccessToken()
      if (token) {
        res = await rawFetch(path, init)
      } else {
        hooks.onAuthFailure()
        throw err
      }
    }
  }

  if (!res.ok) throw await toApiError(res)
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}
