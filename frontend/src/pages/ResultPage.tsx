// 연습 결과: 요약 → 고칠 점 → 질문·내 녹음 → 내 답변(밑줄 팝업) → 자세히 보기
import { useMemo, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import type { AnalyzeResult } from '@/api/types'
import { BackButton, SectionTitle } from '@/components/Page'
import { card, secondaryBtn } from '@/components/ui'
import { useAttempt } from '@/features/practice/api'
import { buildPieces, compareText, LEVEL_LABEL, levelOf, wordsOf, type Level } from '@/lib/transcript'

const DAILY_LIMIT = 3 // 같은 문항 하루 3번

const MODE_TITLE: Record<string, string> = {
  today: '오늘의 연습 결과',
  type: '유형별 연습 결과',
  retry: '다시 해보기 결과',
}

export default function ResultPage() {
  const { attemptId = '' } = useParams()
  const navigate = useNavigate()
  const { data, isPending } = useAttempt(attemptId)

  if (isPending) return <p className="p-10 text-center text-muted">불러오는 중…</p>
  if (!data?.result) return <p className="p-10 text-center text-muted">결과가 아직 없어요</p>
  const r = data.result
  const q = data.question

  return (
    <div className="min-h-full px-[22px] pb-10 pt-6">
      <header className="mb-3.5 flex min-h-10 items-center gap-2.5">
        <BackButton onClick={() => navigate('/')} label="홈으로" />
        <b className="text-[19px] font-black">{MODE_TITLE[data.mode] ?? '연습 결과'}</b>
      </header>

      <section className={`${card} mb-3.5 px-4 py-3.5`}>
        <p className="text-xs text-muted">
          {q.topic} · {q.type}
        </p>
        {/* AI 요약은 2~3문장이라 한 줄 제목보다 작게 */}
        <b className="my-1 block text-[15px] font-bold leading-relaxed">{r.evaluation.summary}</b>
        {data.used_today_expression && (
          <p className="mt-2.5 text-[12.5px] font-bold text-[#3e8a6e]">✓ 오늘의 표현을 썼어요</p>
        )}
        {data.previous && (
          <p className="mt-1 text-[12.5px] font-bold text-sage">
            {compareText(data.previous, { filler_count: r.metrics.filler_count, fix_count: r.corrections.length })}
          </p>
        )}
      </section>

      {r.evaluation.weaknesses.length > 0 && (
        <>
          <SectionTitle>다음에 고칠 점</SectionTitle>
          {r.evaluation.weaknesses.slice(0, 2).map((text, i) => (
            <div key={text} className={`${card} mb-3.5 flex items-start gap-3 px-4 py-3.5 text-sm leading-relaxed`}>
              <span className="grid h-[26px] w-[26px] flex-none place-items-center rounded-full bg-sage text-xs font-black text-white">
                {i + 1}
              </span>
              <p>{text}</p>
            </div>
          ))}
        </>
      )}

      <div className="mb-3.5 rounded-xl bg-soft px-4 py-3.5">
        <p className="text-[11.5px] text-muted">질문 · {q.type}</p>
        <p className="text-sm leading-relaxed">{q.text}</p>
      </div>
      {data.audio_url && <Player url={data.audio_url} durationSec={data.duration_sec} />}
      {data.audio_deleted && (
        <p className="mb-3.5 rounded-xl bg-soft px-4 py-3 text-center text-[12.5px] text-muted">
          녹음을 지웠어요 · 받아 적힌 답변과 피드백은 남아 있어요
        </p>
      )}

      <SectionTitle hint="받아 적힌 텍스트 기준">내 답변</SectionTitle>
      <Answer result={r} />

      {data.mode !== 'today' &&
        (data.attempt_no < DAILY_LIMIT ? (
          <Link to={`/practice/run?mode=retry&q=${encodeURIComponent(q.id)}`} className={`${secondaryBtn} mt-3.5 block`}>
            같은 문항 다시 해보기{' '}
            <span className="ml-1 tracking-[2px] text-sage-deep" aria-label={`오늘 ${data.attempt_no}번 했어요`}>
              {'●'.repeat(data.attempt_no)}
              {'○'.repeat(DAILY_LIMIT - data.attempt_no)}
            </span>
          </Link>
        ) : (
          <Link to={`/practice/run?mode=type&type=${encodeURIComponent(q.type)}`} className={`${secondaryBtn} mt-3.5 block`}>
            비슷한 문항으로 해볼까요?
          </Link>
        ))}

      <Details result={r} />

      <div className="mt-5 flex gap-2.5">
        <Link to="/" replace className={secondaryBtn}>
          홈으로
        </Link>
        {data.mode === 'today' && (
          <Link to={`/practice/run?mode=type&type=${encodeURIComponent(q.type)}`} className={secondaryBtn}>
            이 유형 더 연습하기
          </Link>
        )}
      </div>
    </div>
  )
}

function Player({ url, durationSec }: { url: string; durationSec: number | null }) {
  const audio = useRef<HTMLAudioElement>(null)
  const [playing, setPlaying] = useState(false)
  const s = Math.round(durationSec ?? 0)
  return (
    <div className={`${card} mb-3.5 flex items-center gap-3 px-4 py-3.5`}>
      <audio ref={audio} src={url} onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} />
      <button
        onClick={() => (playing ? audio.current?.pause() : void audio.current?.play())}
        aria-label={playing ? '멈추기' : '내 녹음 듣기'}
        className={`${card} h-[42px] w-[42px] rounded-full! text-sage`}
      >
        {playing ? '❚❚' : '▶'}
      </button>
      <div className="flex h-9 flex-1 items-center gap-[3px]" aria-hidden>
        {[40, 70, 35, 85, 50, 60, 30, 90, 45, 65, 55, 40, 75, 35, 80, 50, 60, 45].map((h, i) => (
          <i key={i} className="flex-1 rounded-[3px] bg-[#d9a877]" style={{ height: `${h}%` }} />
        ))}
      </div>
      <span className="font-num text-[13px] font-black">
        {Math.floor(s / 60)}:{String(s % 60).padStart(2, '0')}
      </span>
    </div>
  )
}

function Answer({ result }: { result: AnalyzeResult }) {
  const pieces = useMemo(
    () => buildPieces(wordsOf(result.transcript), result.corrections),
    [result.transcript, result.corrections],
  )
  const [open, setOpen] = useState<number | null>(null)
  const active = open === null ? null : result.corrections[open]

  if (!pieces.length) {
    return <div className="rounded-xl bg-soft px-4 py-3.5 text-sm text-muted">답변이 잘 들리지 않았어요</div>
  }
  return (
    <div className="rounded-xl bg-soft px-4 py-3.5">
      <p className="text-[14.5px] leading-[1.9]">
        {pieces.map((p, i) => (
          <span key={i}>
            {i > 0 && ' '}
            {p.kind === 'pause' ? (
              <span className="text-faint">…</span>
            ) : p.kind === 'filler' ? (
              <span className="text-faint">{p.text}</span>
            ) : p.fix === null ? (
              p.text
            ) : (
              <button
                onClick={() => setOpen(p.fix)}
                className="inline cursor-pointer text-left underline decoration-alert decoration-wavy underline-offset-4"
              >
                {p.text}
              </button>
            )}
          </span>
        ))}
      </p>
      {active && (
        <div className="mt-2.5 rounded-[14px] border border-line bg-white px-3 py-2.5 text-[12.5px] leading-normal">
          <b>
            {active.original} → {active.corrected}
          </b>
          <br />
          {active.explanation}
        </div>
      )}
    </div>
  )
}

const LEVEL_STYLE: Record<Level, { bar: string; text: string; width: number }> = {
  good: { bar: 'bg-good', text: 'text-[#3e8a6e]', width: 82 },
  ok: { bar: 'bg-[#ebc75e]', text: 'text-[#b48b1e]', width: 62 },
  practice: { bar: 'bg-sage-deep', text: 'text-alert', width: 40 },
}

function Details({ result }: { result: AnalyzeResult }) {
  const { metrics: m, pronunciation: p } = result
  const rows: { label: string; level: Level; num: string; width?: number }[] = [
    ...(p
      ? [
          { label: '발음', level: levelOf.score(p.accuracy), num: `${Math.round(p.accuracy)}`, width: p.accuracy },
          { label: '유창성', level: levelOf.score(p.fluency), num: `${Math.round(p.fluency)}`, width: p.fluency },
          ...(p.prosody == null
            ? []
            : [{ label: '운율', level: levelOf.score(p.prosody), num: `${Math.round(p.prosody)}`, width: p.prosody }]),
        ]
      : []),
    { label: '말하기 속도', level: levelOf.wpm(m.wpm), num: `${Math.round(m.wpm)} WPM` },
    { label: '필러', level: levelOf.filler(m.filler_count), num: `${m.filler_count}회` },
    { label: '머뭇거림', level: levelOf.pause(m.long_pause_count), num: `${m.long_pause_count}회` },
  ]
  const [showNum, setShowNum] = useState(false)

  return (
    <details className={`${card} mt-3.5 px-4 py-3.5`}>
      <summary className="flex cursor-pointer list-none justify-between text-sm font-black">
        자세히 보기 <small className="text-[11.5px] font-normal text-muted">발음 · 속도 · 필러</small>
      </summary>
      <div className="mt-3">
        {rows.map((row) => {
          const st = LEVEL_STYLE[row.level]
          return (
            <button
              key={row.label}
              onClick={() => setShowNum((v) => !v)}
              className="my-2 grid w-full grid-cols-[72px_1fr_64px] items-center gap-2 text-left text-[12.5px]"
            >
              <span>{row.label}</span>
              <span className="h-3 rounded-full bg-soft p-[3px]">
                <i className={`block h-full rounded-full ${st.bar}`} style={{ width: `${row.width ?? st.width}%` }} />
              </span>
              <em className={`text-right font-bold not-italic ${showNum ? 'font-num text-ink' : st.text}`}>
                {showNum ? row.num : LEVEL_LABEL[row.level]}
              </em>
            </button>
          )
        })}
        {!p && <p className="text-[11.5px] text-muted">이번에는 발음 점수 없이 텍스트 결과만 보여 줘요</p>}
        <p className="text-[11.5px] text-muted">막대를 누르면 숫자로 볼 수 있어요</p>
      </div>
    </details>
  )
}
