// 오늘의 표현 카드 (홈) · 짧은 안내 상자 (연습·분석 대기 화면)
import { useEffect, useRef, useState } from 'react'
import type { ExpressionOut } from '@/api/types'
import { card } from '@/components/ui'
import { useTodayExpression } from '@/features/practice/api'

export function PlayButton({ url, size = 32 }: { url: string; size?: number }) {
  const audio = useRef<HTMLAudioElement | null>(null)
  const [playing, setPlaying] = useState(false)
  useEffect(() => () => audio.current?.pause(), []) // 화면을 떠나면 멈춘다
  const toggle = () => {
    audio.current ??= Object.assign(new Audio(url), { onended: () => setPlaying(false) })
    if (playing) {
      audio.current.pause()
      setPlaying(false)
    } else {
      setPlaying(true)
      audio.current.play().catch(() => setPlaying(false)) // 파일이 없거나 재생이 막히면 원래대로
    }
  }
  return (
    <button
      onClick={toggle}
      aria-label={playing ? '멈추기' : '예문 듣기'}
      style={{ width: size, height: size }}
      className={`${card} grid flex-none place-items-center rounded-full! text-xs text-sage`}
    >
      {playing ? '❚❚' : '▶'}
    </button>
  )
}

/** 홈: 표현 + 뜻 + 예문 + 듣기 */
export function TodayExpressionCard() {
  const { data: e } = useTodayExpression()
  if (!e) return null
  return (
    <div className="mt-4 rounded-xl bg-soft px-4 py-3.5">
      <div className="flex items-center justify-between">
        <small className="text-[11.5px] font-bold text-sage">오늘의 표현</small>
        <PlayButton url={e.audio_url} />
      </div>
      <b className="my-0.5 block font-num text-xl font-black">{e.text}…</b>
      <p className="text-xs text-muted">{e.meaning}</p>
      <q className="mt-1.5 block text-[12.5px] italic leading-normal [quotes:none]">{e.example}</q>
    </div>
  )
}

/** 연습·분석 대기 화면 아래의 작은 상자 */
export function ExpressionTip({ label, withMeaning = false }: { label: string; withMeaning?: boolean }) {
  const { data: e } = useTodayExpression()
  if (!e) return null
  return <Tip label={label} e={e} withMeaning={withMeaning} />
}

function Tip({ label, e, withMeaning }: { label: string; e: ExpressionOut; withMeaning: boolean }) {
  return (
    <aside className="mt-[18px] w-full rounded-xl bg-soft px-4 py-3 text-left">
      <small className="block text-[11px] font-bold text-sage">{label}</small>
      <b className="font-num text-base font-black">{e.text}…</b>
      {withMeaning && <p className="text-xs text-muted">{e.meaning}</p>}
    </aside>
  )
}
