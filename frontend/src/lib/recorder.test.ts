import { encodeWav } from '@/lib/recorder'

describe('encodeWav', () => {
  it('16kHz 모노 16bit WAV 헤더와 샘플을 쓴다', async () => {
    const blob = encodeWav(new Float32Array([0, 1, -1, 2]), 16_000)
    const v = new DataView(await blob.arrayBuffer())
    const tag = (at: number) => String.fromCharCode(...new Uint8Array(v.buffer, at, 4))

    expect(blob.type).toBe('audio/wav')
    expect(blob.size).toBe(44 + 4 * 2)
    expect(tag(0)).toBe('RIFF')
    expect(tag(8)).toBe('WAVE')
    expect(v.getUint16(22, true)).toBe(1) // 모노
    expect(v.getUint32(24, true)).toBe(16_000)
    expect(v.getUint16(34, true)).toBe(16)
    expect(v.getUint32(40, true)).toBe(8)
    expect(v.getInt16(46, true)).toBe(0x7fff)
    expect(v.getInt16(48, true)).toBe(-0x8000)
    expect(v.getInt16(50, true)).toBe(0x7fff) // 범위를 넘으면 잘라낸다
  })
})
