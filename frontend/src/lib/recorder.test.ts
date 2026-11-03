import { detectTechnicalFailure, pickMimeType } from '@/lib/recorder'

describe('pickMimeType', () => {
  it('Chrome은 webm/opus', () => {
    expect(pickMimeType((t) => t.startsWith('audio/webm'))).toBe('audio/webm;codecs=opus')
  })
  it('Safari는 mp4', () => {
    expect(pickMimeType((t) => t === 'audio/mp4')).toBe('audio/mp4')
  })
  it('지원 형식이 없으면 null', () => {
    expect(pickMimeType(() => false)).toBeNull()
  })
})

describe('detectTechnicalFailure (PRD D8)', () => {
  it('정상 녹음은 재녹음 불가', () => {
    expect(detectTechnicalFailure(60_000, 0.4)).toBeNull()
  })
  it('3초 미만 / 무음 / 마이크 오류는 기술 실패', () => {
    expect(detectTechnicalFailure(2_000, 0.4)).toBe('too_short')
    expect(detectTechnicalFailure(60_000, 0.001)).toBe('silent')
    expect(detectTechnicalFailure(60_000, 0.4, true)).toBe('mic_error')
  })
})
