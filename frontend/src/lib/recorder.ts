// WAV(16kHz, 모노, 16bit) 녹음기. MediaRecorder는 webm/mp4만 만들어서 쓰지 않는다.
// 마이크 → AudioContext(16kHz로 리샘플) → AudioWorklet이 PCM 조각을 모음 → 멈출 때 WAV로 묶음
export const SAMPLE_RATE = 16_000
export const MAX_RECORDING_SEC = 180 // 3:00 자동 종료
export const SHORT_RECORDING_SEC = 10 // 미만이면 "조금 더 말해 볼까요?" 안내 (제출은 허용)

const TAP_WORKLET = `
registerProcessor('pcm-tap', class extends AudioWorkletProcessor {
  process(inputs) {
    const ch = inputs[0][0]
    if (ch) this.port.postMessage(ch.slice(0))
    return true
  }
})`

export interface Recording {
  blob: Blob
  durationSec: number
}

export interface Recorder {
  stop: () => Promise<Recording>
  /** 녹음을 버린다 (그만하기, 다시 녹음) */
  cancel: () => void
}

export async function startRecording(): Promise<Recorder> {
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
  })
  const ctx = new AudioContext({ sampleRate: SAMPLE_RATE })
  try {
    const url = URL.createObjectURL(new Blob([TAP_WORKLET], { type: 'text/javascript' }))
    await ctx.audioWorklet.addModule(url)
    URL.revokeObjectURL(url)
  } catch (e) {
    stream.getTracks().forEach((t) => t.stop())
    void ctx.close()
    throw e
  }

  const source = ctx.createMediaStreamSource(stream)
  // 출력이 0개인 노드도 입력이 연결돼 있으면 계속 처리된다
  const tap = new AudioWorkletNode(ctx, 'pcm-tap', { numberOfOutputs: 0 })
  const chunks: Float32Array[] = []
  tap.port.onmessage = (e: MessageEvent<Float32Array>) => chunks.push(e.data)
  source.connect(tap)

  const release = () => {
    source.disconnect()
    tap.port.onmessage = null
    stream.getTracks().forEach((t) => t.stop())
    void ctx.close()
  }

  return {
    stop: async () => {
      const rate = ctx.sampleRate // 브라우저가 16kHz를 거부했다면 실제 값으로 기록된다
      release()
      const samples = concat(chunks)
      return { blob: encodeWav(samples, rate), durationSec: samples.length / rate }
    },
    cancel: release,
  }
}

function concat(chunks: Float32Array[]): Float32Array {
  const out = new Float32Array(chunks.reduce((n, c) => n + c.length, 0))
  let offset = 0
  for (const c of chunks) {
    out.set(c, offset)
    offset += c.length
  }
  return out
}

/** Float32 PCM(-1~1) → 16bit 모노 WAV */
export function encodeWav(samples: Float32Array, sampleRate = SAMPLE_RATE): Blob {
  const buf = new ArrayBuffer(44 + samples.length * 2)
  const v = new DataView(buf)
  const str = (at: number, s: string) => [...s].forEach((c, i) => v.setUint8(at + i, c.charCodeAt(0)))

  str(0, 'RIFF')
  v.setUint32(4, 36 + samples.length * 2, true)
  str(8, 'WAVE')
  str(12, 'fmt ')
  v.setUint32(16, 16, true) // fmt 청크 크기
  v.setUint16(20, 1, true) // PCM
  v.setUint16(22, 1, true) // 모노
  v.setUint32(24, sampleRate, true)
  v.setUint32(28, sampleRate * 2, true) // 초당 바이트
  v.setUint16(32, 2, true) // 블록 크기
  v.setUint16(34, 16, true) // 16bit
  str(36, 'data')
  v.setUint32(40, samples.length * 2, true)
  samples.forEach((x, i) => {
    const s = Math.max(-1, Math.min(1, x))
    v.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true)
  })
  return new Blob([buf], { type: 'audio/wav' })
}
