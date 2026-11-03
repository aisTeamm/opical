// MediaRecorder 래퍼 (frontend/CLAUDE.md): Chrome webm/opus, Safari mp4
export const MAX_RECORDING_MS = 180_000 // 3분 자동 정지 (PRD D8)
export const MIN_VALID_RECORDING_MS = 3_000 // 3초 미만 = 기술 실패(too_short) → 재녹음 1회 허용

const CANDIDATE_TYPES = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/webm', 'audio/ogg;codecs=opus'] as const

export function pickMimeType(isSupported: (t: string) => boolean = (t) => MediaRecorder.isTypeSupported(t)): string | null {
  return CANDIDATE_TYPES.find((t) => isSupported(t)) ?? null
}

export type TechnicalFailure = 'too_short' | 'silent' | 'mic_error'

/** 모의고사 재녹음 허용 판단 (PRD D8). 정상 녹음이면 null */
export function detectTechnicalFailure(durationMs: number, peakLevel: number, micError = false): TechnicalFailure | null {
  if (micError) return 'mic_error'
  if (durationMs < MIN_VALID_RECORDING_MS) return 'too_short'
  if (peakLevel < 0.02) return 'silent'
  return null
}
