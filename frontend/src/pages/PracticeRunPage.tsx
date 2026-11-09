// 문항 진행: 질문 듣기 → 녹음 → 내 녹음 듣기 → 분석받기(S3 업로드)
// ?mode=today (오늘의 연습) | ?mode=type&type=묘사 (유형별) | ?mode=retry&q=문항id (다시 해보기)
import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useBlocker, useNavigate, useSearchParams } from 'react-router'
import { backBtn, card, cta, smallBtn } from '@/components/ui'
import {
  createAttempt,
  submitAttempt,
  uploadRecording,
  useRunQuestion,
  type RunMode,
} from '@/features/practice/api'
import { useRecorder } from '@/features/recording/useRecorder'
import { ApiError } from '@/lib/http'
import { MAX_RECORDING_SEC, SHORT_RECORDING_SEC } from '@/lib/recorder'
import { speak } from '@/lib/speech'

// ponytail: expressions 테이블을 만들면 서버에서 받는다
const TODAY_EXPRESSION = 'Well, let me see…'
const TITLE: Record<RunMode, string> = { today: '오늘의 연습', type: '유형별 연습', retry: '다시 해보기' }

const mmss = (s: number) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`
const lengthText = (sec: number) => {
  const s = Math.round(sec)
  return s >= 60 ? `${Math.floor(s / 60)}분 ${s % 60}초` : `${s}초`
}
const recordingHint = (sec: number) =>
  sec < 60 ? '녹음 중 · 1~2분이 좋아요' : sec < 120 ? '좋은 길이예요' : sec < 170 ? '충분히 말했어요' : '10초 뒤 자동으로 끝나요'

export default function PracticeRunPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [params] = useSearchParams()
  const mode: RunMode = params.get('mode') === 'type' ? 'type' : params.get('mode') === 'retry' ? 'retry' : 'today'
  const { data: q, isPending, error } = useRunQuestion(mode, (mode === 'type' ? params.get('type') : params.get('q')) ?? '')
  const recorder = useRecorder()

  const [playing, setPlaying] = useState(false)
  const [heard, setHeard] = useState(false)
  // 오늘의 연습은 질문을 한 번 들어야 자막·녹음이 열린다. 유형별·다시 해보기는 바로 열려 있다
  const unlocked = mode !== 'today' || heard
  const [askedToListen, setAskedToListen] = useState(false)
  const [showSub, setShowSub] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [submitError, setSubmitError] = useState<string | null>(null)
  const stopQuestion = useRef<() => void>(() => undefined)
  const leaving = useRef(false)

  // 뒤로 가기(브라우저 뒤로 포함)는 항상 "연습을 그만할까요?"
  const blocker = useBlocker(() => !leaving.current)
  useEffect(() => () => stopQuestion.current(), [])

  const playQuestion = () => {
    if (!q || playing) return
    setPlaying(true)
    const done = () => {
      setPlaying(false)
      setHeard(true)
    }
    if (q.audio_url) {
      const audio = new Audio(q.audio_url)
      audio.onended = done
      audio.play().catch(done)
      stopQuestion.current = () => audio.pause()
    } else {
      stopQuestion.current = speak(q.text, done) // ponytail: TTS mp3를 만들기 전까지 브라우저 음성
    }
  }

  const onRecordClick = () => {
    if (recorder.phase === 'recording') return void recorder.stop()
    if (recorder.phase !== 'idle') return
    if (!unlocked) return setAskedToListen(true)
    stopQuestion.current()
    void recorder.start()
  }

  // 내 녹음 듣기: 업로드 전까지 녹음은 메모리에만 있다
  const playbackUrl = useMemo(
    () => (recorder.recording ? URL.createObjectURL(recorder.recording.blob) : null),
    [recorder.recording],
  )
  useEffect(() => () => void (playbackUrl && URL.revokeObjectURL(playbackUrl)), [playbackUrl])
  const myAudio = useRef<HTMLAudioElement>(null)
  const [myPlaying, setMyPlaying] = useState(false)

  const submit = async () => {
    if (!q || !recorder.recording) return
    setSubmitting(true)
    setSubmitError(null)
    try {
      const attempt = await createAttempt({ mode, question_id: q.id })
      await uploadRecording(attempt, recorder.recording.blob)
      await submitAttempt(attempt.attempt_id, recorder.recording.durationSec) // 여기서 오늘의 알이 놓인다
      queryClient.removeQueries({ queryKey: ['practice'] }) // 다음에 오면 다음 문항
      void queryClient.invalidateQueries({ queryKey: ['home'] })
      void queryClient.invalidateQueries({ queryKey: ['carton'] })
      leaving.current = true
      navigate(`/analyze/${attempt.attempt_id}`, { replace: true })
    } catch (e) {
      setSubmitError(
        e instanceof ApiError && e.code === 'DAILY_LIMIT' ? e.message : '녹음을 올리지 못했어요. 다시 눌러 주세요.',
      )
      setSubmitting(false)
    }
  }

  if (isPending) return <p className="p-10 text-center text-muted">문항을 고르는 중…</p>
  if (error || !q) {
    return (
      <div className="flex min-h-dvh flex-col items-center justify-center gap-4 px-6 text-center text-muted">
        <p>{error instanceof ApiError && error.status === 409 ? error.message : '문항을 불러오지 못했어요'}</p>
        <Link to={mode === 'today' ? '/' : '/practice'} replace className="font-bold text-sage">
          돌아가기
        </Link>
      </div>
    )
  }

  const sec = recorder.sec
  const ringColor = sec >= 120 ? 'var(--color-sage-deep)' : 'var(--color-good)'
  const hint =
    recorder.phase === 'starting'
      ? '마이크를 켜는 중…'
      : recorder.phase === 'recording'
        ? recordingHint(sec)
        : !unlocked
          ? askedToListen
            ? '질문을 먼저 들어 볼까요?'
            : '질문을 듣고 나면 녹음할 수 있어요'
          : '버튼을 눌러 녹음을 시작해요'

  return (
    <div className="min-h-full px-[22px] pb-10 pt-6">
      <header className="mb-3.5 flex min-h-10 items-center gap-2.5">
        <button onClick={() => navigate(mode === 'today' ? '/' : '/practice')} aria-label="뒤로" className={backBtn}>
          ‹
        </button>
        <b className="text-[19px] font-black">{TITLE[mode]}</b>
        <span className="ml-auto rounded-full bg-soft px-3 py-1.5 text-xs font-bold">
          {mode === 'today' ? `${q.topic} · ${q.type}` : `${q.type} · ${q.topic}`}
        </span>
      </header>

      <section className={`${card} p-4`}>
        <div className="flex items-center gap-3">
          <InterviewerEgg />
          <div>
            <b className="text-[15px]">Eva 면접관</b>
            <p className="text-xs text-muted">
              {playing ? '질문 재생 중…' : heard ? '질문을 다 들었어요' : '질문을 들어 볼까요?'}
            </p>
          </div>
          <SpeakerBars on={playing} />
        </div>
        <div className="mt-3 flex gap-2">
          <button className={smallBtn} onClick={playQuestion} disabled={playing || heard}>
            ▶ 질문 듣기
          </button>
          <button className={smallBtn} onClick={playQuestion} disabled={playing || !heard}>
            ↻ 다시듣기
          </button>
          <button className={smallBtn} onClick={() => setShowSub((v) => !v)} disabled={!unlocked}>
            자막
          </button>
        </div>
        {showSub && <p className="mt-3 rounded-xl bg-soft px-3.5 py-3 text-[13px] leading-relaxed">{q.text}</p>}
      </section>

      {recorder.phase !== 'done' ? (
        <section className="mt-6 flex flex-col items-center">
          <div
            className="h-[150px] w-[150px] rounded-full border border-line p-2.5"
            style={{
              background: `conic-gradient(${ringColor} ${(sec / MAX_RECORDING_SEC) * 360}deg, var(--color-track) 0)`,
            }}
          >
            <button
              onClick={onRecordClick}
              disabled={recorder.phase === 'starting'}
              aria-label={recorder.phase === 'recording' ? '녹음 멈추기' : '녹음 시작'}
              className="grid h-full w-full place-items-center rounded-full border border-line bg-paper disabled:opacity-50"
            >
              <span
                className={`bg-sage transition-all ${
                  recorder.phase === 'recording' ? 'h-9 w-9 rounded-[10px]' : 'h-[46px] w-[46px] rounded-full'
                }`}
              />
            </button>
          </div>
          <p className="mt-2.5 font-num text-[40px] font-black tabular-nums">{mmss(sec)}</p>
          <p className="min-h-[18px] text-[12.5px] text-muted">{recorder.error ?? hint}</p>
          {recorder.phase === 'recording' && (
            <button className={`${cta} mt-3`} onClick={() => void recorder.stop()}>
              다 말했어요
            </button>
          )}
        </section>
      ) : (
        <section className={`${card} mt-5 p-4 text-center`}>
          <p className="text-xs text-muted">녹음이 끝났어요</p>
          <b className="mb-3 mt-0.5 block font-num text-[28px] font-black">
            {lengthText(recorder.recording?.durationSec ?? 0)}
          </b>
          <audio
            ref={myAudio}
            src={playbackUrl ?? undefined}
            onPlay={() => setMyPlaying(true)}
            onPause={() => setMyPlaying(false)}
          />
          <div className="flex gap-2.5">
            <button
              className={smallBtn}
              onClick={() => (myPlaying ? myAudio.current?.pause() : void myAudio.current?.play())}
            >
              {myPlaying ? '❚❚ 멈추기' : '▶ 내 녹음 듣기'}
            </button>
            <button className={smallBtn} onClick={recorder.reset} disabled={submitting}>
              ↺ 다시 녹음
            </button>
          </div>
          {(recorder.recording?.durationSec ?? 0) < SHORT_RECORDING_SEC && (
            <p className="mt-2.5 text-[12.5px] font-bold text-alert">조금 짧아요. 조금 더 말해 볼까요?</p>
          )}
          <button className={`${cta} mt-4`} onClick={() => void submit()} disabled={submitting}>
            {submitting ? '올리는 중…' : '분석받기'}
          </button>
          {submitError && <p className="mt-2 text-[12.5px] font-bold text-alert">{submitError}</p>}
        </section>
      )}

      <aside className="mt-[18px] rounded-xl bg-soft px-4 py-3">
        <small className="block text-[11px] font-bold text-sage">오늘의 표현 써 보기</small>
        <b className="font-num text-base font-black">{TODAY_EXPRESSION}</b>
      </aside>

      {blocker.state === 'blocked' && (
        <QuitDialog
          onQuit={() => {
            stopQuestion.current()
            recorder.reset()
            blocker.proceed()
          }}
          onStay={() => blocker.reset()}
        />
      )}
    </div>
  )
}

function QuitDialog({ onQuit, onStay }: { onQuit: () => void; onStay: () => void }) {
  return (
    <div className="fixed inset-0 z-20 mx-auto grid max-w-[430px] place-items-center bg-[#4a3b2c55] p-6">
      <div role="dialog" aria-modal="true" className={`${card} w-full px-5 pb-[18px] pt-6 text-center`}>
        <b className="block text-lg font-black">연습을 그만할까요?</b>
        <p className="mb-1.5 mt-2 text-[13.5px] text-muted">지금 나가면 녹음한 답변이 저장되지 않아요.</p>
        <div className="mt-3 flex gap-2.5">
          <button className={`${card} flex-1 py-3.5 text-[15px] font-black`} onClick={onQuit}>
            그만하기
          </button>
          <button className="flex-1 rounded-xl bg-sage py-3.5 text-[15px] font-black text-white" onClick={onStay}>
            계속하기
          </button>
        </div>
      </div>
    </div>
  )
}

function SpeakerBars({ on }: { on: boolean }) {
  return (
    <div className="ml-auto flex h-6 items-center gap-1" aria-hidden>
      {[0, 0.2, 0.4, 0.1].map((delay) => (
        <i
          key={delay}
          className={`h-1.5 w-[5px] rounded-[3px] ${on ? 'bg-sage-deep' : 'bg-[#dce4e0]'}`}
          style={on ? { animation: `speak .9s ease-in-out ${delay}s infinite` } : undefined}
        />
      ))}
    </div>
  )
}

function InterviewerEgg() {
  return (
    <svg viewBox="0 0 100 120" className="h-[65px] w-[54px]" aria-hidden>
      <path d="M50 5C77 5 94 50 94 74C94 100 74 116 50 116C26 116 6 100 6 74C6 50 23 5 50 5Z" fill="#F7D3C4" />
      <ellipse cx="32" cy="34" rx="8" ry="15" fill="#fff" opacity=".7" transform="rotate(22 32 34)" />
      <circle cx="34" cy="72" r="9" fill="none" stroke="#5B4632" strokeWidth="2.4" />
      <circle cx="62" cy="72" r="9" fill="none" stroke="#5B4632" strokeWidth="2.4" />
      <path d="M43 72 H53" stroke="#5B4632" strokeWidth="2.4" />
      <circle cx="34" cy="73" r="2.6" fill="#5B4632" />
      <circle cx="62" cy="73" r="2.6" fill="#5B4632" />
      <path d="M42 90 Q48 95 54 90" stroke="#5B4632" strokeWidth="2.6" fill="none" strokeLinecap="round" />
    </svg>
  )
}
