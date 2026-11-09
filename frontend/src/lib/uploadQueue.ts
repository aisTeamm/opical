// 녹음 업로드: 백엔드가 준 presigned URL로 S3에 직접 PUT, 실패하면 잠깐 쉬었다 다시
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
