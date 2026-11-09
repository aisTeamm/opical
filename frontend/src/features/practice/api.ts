import { useQuery } from '@tanstack/react-query'
import type {
  AttemptOut,
  CartonOut,
  CreateAttemptRequest,
  CreateAttemptResponse,
  HomeOut,
  ProfileIn,
  ProfileOut,
  QuestionOut,
  SubmitResponse,
} from '@/api/types'
import { request } from '@/lib/http'
import { putWithRetry } from '@/lib/uploadQueue'

export function useTodayQuestion() {
  return useQuery({
    queryKey: ['practice', 'today'],
    queryFn: () => request<QuestionOut>('/practice/today'),
    staleTime: Infinity, // 화면에 있는 동안 문항이 바뀌지 않게. 제출하면 지운다
  })
}

export function useHome() {
  return useQuery({ queryKey: ['home'], queryFn: () => request<HomeOut>('/home') })
}

/** 온보딩 전에는 프로필이 없으므로(404) enabled로 막는다 */
export function useProfile(enabled = true) {
  return useQuery({ queryKey: ['profile'], queryFn: () => request<ProfileOut>('/me/profile'), enabled })
}

export function saveProfile(body: ProfileIn): Promise<ProfileOut> {
  return request<ProfileOut>('/me/profile', { method: 'PUT', body: JSON.stringify(body) })
}

export function useCarton() {
  return useQuery({ queryKey: ['carton'], queryFn: () => request<CartonOut>('/me/carton') })
}

/** 분석 중이면 2초마다 다시 묻는다 */
export function useAttempt(id: string, poll = false) {
  return useQuery({
    queryKey: ['attempt', id],
    queryFn: () => request<AttemptOut>(`/attempts/${id}`),
    refetchInterval: (q) => (poll && q.state.data?.status === 'analyzing' ? 2000 : false),
  })
}

export function createAttempt(body: CreateAttemptRequest): Promise<CreateAttemptResponse> {
  return request<CreateAttemptResponse>('/attempts', { method: 'POST', body: JSON.stringify(body) })
}

export async function uploadRecording(attempt: CreateAttemptResponse, blob: Blob): Promise<void> {
  await putWithRetry(attempt.upload_url, blob, { 'Content-Type': attempt.content_type })
}

export function submitAttempt(id: string, durationSec: number): Promise<SubmitResponse> {
  return request<SubmitResponse>(`/attempts/${id}/submit`, {
    method: 'POST',
    body: JSON.stringify({ duration_sec: Math.round(durationSec * 10) / 10 }),
  })
}
