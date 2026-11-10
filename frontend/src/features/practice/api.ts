import { useQuery } from '@tanstack/react-query'
import type {
  AttemptOut,
  CartonOut,
  CreateAttemptRequest,
  CreateAttemptResponse,
  DeletedCount,
  ExamIn,
  ExamOut,
  ExamPatch,
  ExamStatus,
  ExpressionDay,
  ExpressionOut,
  HomeOut,
  ProfileIn,
  ProfileOut,
  QuestionOut,
  RecordingItem,
  RecordItem,
  StudyIn,
  StudyList,
  StudyOut,
  SubmitResponse,
} from '@/api/types'
import { request } from '@/lib/http'
import { putWithRetry } from '@/lib/uploadQueue'

export type RunMode = 'today' | 'type' | 'retry'

/** 문항 진행 화면의 문항. today: 오늘의 연습, type: 유형(key) 안에서 1문항, retry: 같은 문항(key = 문항 id) */
export function useRunQuestion(mode: RunMode, key = '') {
  const path =
    mode === 'today'
      ? '/practice/today'
      : mode === 'type'
        ? `/practice/type/${encodeURIComponent(key)}`
        : `/practice/question/${encodeURIComponent(key)}`
  return useQuery({
    queryKey: ['practice', mode, key],
    queryFn: () => request<QuestionOut>(path),
    staleTime: Infinity, // 화면에 있는 동안 문항이 바뀌지 않게. 제출하면 지운다
    retry: false, // 하루 3번을 다 했으면(409) 다시 묻지 않는다
  })
}

export const useTodayQuestion = () => useRunQuestion('today')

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

export function useTodayExpression() {
  return useQuery({
    queryKey: ['expressions', 'today'],
    queryFn: () => request<ExpressionOut>('/expressions/today'),
    staleTime: Infinity,
  })
}

export function useExpressions() {
  return useQuery({ queryKey: ['expressions'], queryFn: () => request<ExpressionDay[]>('/expressions') })
}

export function useRecords() {
  return useQuery({ queryKey: ['records'], queryFn: () => request<RecordItem[]>('/records') })
}

export function useExamStatus() {
  return useQuery({ queryKey: ['exams'], queryFn: () => request<ExamStatus>('/me/exams') })
}

export function registerExam(body: ExamIn): Promise<ExamOut> {
  return request<ExamOut>('/me/exams', { method: 'POST', body: JSON.stringify(body) })
}

export function updateExam(id: number, body: ExamPatch): Promise<ExamOut> {
  return request<ExamOut>(`/me/exams/${id}`, { method: 'PATCH', body: JSON.stringify(body) })
}

export function useStudies() {
  return useQuery({ queryKey: ['studies'], queryFn: () => request<StudyList>('/studies') })
}

export function useStudy(id: string) {
  return useQuery({ queryKey: ['studies', id], queryFn: () => request<StudyOut>(`/studies/${id}`) })
}

export function createStudy(body: StudyIn): Promise<StudyOut> {
  return request<StudyOut>('/studies', { method: 'POST', body: JSON.stringify(body) })
}

export function joinStudy(id: number): Promise<StudyOut> {
  return request<StudyOut>(`/studies/${id}/join`, { method: 'POST' })
}

/** 응원 👏 보내기·취소. 바뀐 스터디를 돌려준다 */
export function cheer(studyId: number, toUserId: number, on: boolean): Promise<StudyOut> {
  return on
    ? request<StudyOut>(`/studies/${studyId}/cheers`, { method: 'POST', body: JSON.stringify({ to_user_id: toUserId }) })
    : request<StudyOut>(`/studies/${studyId}/cheers/${toUserId}`, { method: 'DELETE' })
}

export function useRecordings() {
  return useQuery({ queryKey: ['recordings'], queryFn: () => request<RecordingItem[]>('/me/recordings') })
}

/** id를 주면 하나, 안 주면 전부 지운다 (S3 파일 삭제, 텍스트 결과는 남음) */
export function deleteRecordings(attemptId?: string): Promise<DeletedCount> {
  return request<DeletedCount>(attemptId ? `/me/recordings/${attemptId}` : '/me/recordings', { method: 'DELETE' })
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
