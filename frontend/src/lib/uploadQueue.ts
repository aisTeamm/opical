// 업로드는 이 모듈에서만 한다 (frontend/CLAUDE.md). 서명 URL로 S3에 직접 PUT (절대 규칙 7)
// TODO(feature/fe-*-upload-queue): 오프라인 보관, 진행 상태 store, complete 호출
export const MAX_UPLOAD_RETRIES = 3

export async function putWithRetry(
  url: string,
  blob: Blob,
  headers: Record<string, string>,
  retries = MAX_UPLOAD_RETRIES,
  fetchImpl: typeof fetch = fetch,
): Promise<void> {
  let lastError: unknown
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      const res = await fetchImpl(url, { method: 'PUT', body: blob, headers })
      if (res.ok) return
      lastError = new Error(`upload failed: ${res.status}`)
    } catch (e) {
      lastError = e
    }
    if (attempt < retries) await new Promise((r) => setTimeout(r, 2 ** attempt * 500))
  }
  throw lastError
}
