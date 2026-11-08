import { useQuery } from '@tanstack/react-query'
import type { CreateAttemptRequest, CreateAttemptResponse, QuestionOut } from '@/api/types'
import { request } from '@/lib/http'
import { putWithRetry } from '@/lib/uploadQueue'

export function useTodayQuestion() {
  return useQuery({
    queryKey: ['practice', 'today'],
    queryFn: () => request<QuestionOut>('/practice/today'),
    staleTime: Infinity, // 화면에 있는 동안 문항이 바뀌지 않게
  })
}

/** attempt를 만들고 S3에 녹음을 올린다. 업로드가 실패하면 같은 attempt로 다시 시도할 수 있게 돌려준다. */
export async function createAttempt(body: CreateAttemptRequest): Promise<CreateAttemptResponse> {
  return request<CreateAttemptResponse>('/attempts', { method: 'POST', body: JSON.stringify(body) })
}

export async function uploadRecording(attempt: CreateAttemptResponse, blob: Blob): Promise<void> {
  await putWithRetry(attempt.upload_url, blob, { 'Content-Type': attempt.content_type })
}
