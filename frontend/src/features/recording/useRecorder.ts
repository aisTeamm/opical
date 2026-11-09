// 녹음 상태: idle → starting → recording → done. 3:00이 되면 자동으로 멈춘다.
import { useCallback, useEffect, useRef, useState } from 'react'
import { MAX_RECORDING_SEC, startRecording, type Recorder, type Recording } from '@/lib/recorder'

export type RecordPhase = 'idle' | 'starting' | 'recording' | 'done'

export function useRecorder() {
  const [phase, setPhase] = useState<RecordPhase>('idle')
  const [sec, setSec] = useState(0)
  const [recording, setRecording] = useState<Recording | null>(null)
  const [error, setError] = useState<string | null>(null)
  const rec = useRef<Recorder | null>(null)
  const timer = useRef<number | undefined>(undefined)

  const stop = useCallback(async () => {
    const r = rec.current
    if (!r) return
    rec.current = null
    window.clearInterval(timer.current)
    setRecording(await r.stop())
    setPhase('done')
  }, [])

  const start = useCallback(async () => {
    setError(null)
    setPhase('starting')
    try {
      rec.current = await startRecording()
    } catch {
      setError('마이크를 쓸 수 없어요. 브라우저에서 마이크 권한을 허용해 주세요.')
      setPhase('idle')
      return
    }
    const t0 = performance.now()
    setSec(0)
    setPhase('recording')
    timer.current = window.setInterval(() => {
      const s = Math.floor((performance.now() - t0) / 1000)
      setSec(s)
      if (s >= MAX_RECORDING_SEC) void stop()
    }, 250)
  }, [stop])

  /** 녹음을 버리고 처음으로 (다시 녹음, 그만하기) */
  const reset = useCallback(() => {
    window.clearInterval(timer.current)
    rec.current?.cancel()
    rec.current = null
    setRecording(null)
    setSec(0)
    setPhase('idle')
  }, [])

  useEffect(
    () => () => {
      window.clearInterval(timer.current)
      rec.current?.cancel()
    },
    [],
  )

  return { phase, sec, recording, error, start, stop, reset }
}
