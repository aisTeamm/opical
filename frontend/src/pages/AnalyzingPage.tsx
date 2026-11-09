// 분석 대기: 2초마다 상태를 묻고, 끝나면 결과 화면으로. 알은 제출할 때 이미 놓였다.
import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { Nest } from '@/components/Nest'
import { secondaryBtn } from '@/components/ui'
import { useAttempt } from '@/features/practice/api'

// AI가 진행 단계를 알려 주지 않아서 시간(초)에 맞춰 넘긴다
const STEPS = [
  { label: '녹음 올리는 중', at: 0 },
  { label: '발음 듣는 중', at: 2 },
  { label: '피드백 쓰는 중', at: 6 },
]
const SLOW_SEC = 60

export default function AnalyzingPage() {
  const { attemptId = '' } = useParams()
  const navigate = useNavigate()
  const { data } = useAttempt(attemptId, true)
  const [elapsed, setElapsed] = useState(0)

  useEffect(() => {
    const t0 = Date.now()
    const timer = window.setInterval(() => setElapsed((Date.now() - t0) / 1000), 500)
    return () => window.clearInterval(timer)
  }, [])

  useEffect(() => {
    if (data?.status === 'done') navigate(`/result/${attemptId}`, { replace: true })
  }, [data?.status, attemptId, navigate])

  const failed = data?.status === 'failed'
  const slow = elapsed > SLOW_SEC

  return (
    <section className="flex min-h-full flex-col items-center px-[22px] pb-10 pt-[70px] text-center">
      <Nest className="h-[186px] w-[200px]" />
      {failed ? (
        <>
          <b className="mb-2 mt-2 block text-xl font-black">분석하지 못했어요</b>
          <p className="text-sm text-muted">오늘의 알은 이미 놓였어요. 다음 연습에서 다시 해 봐요.</p>
        </>
      ) : (
        <>
          <b className="mb-3 mt-2 block text-xl font-black">분석하고 있어요</b>
          <ol className="mb-2.5 inline-flex flex-col gap-2 text-left">
            {STEPS.map(({ label, at }) => {
              const on = elapsed >= at
              return (
                <li key={label} className={`relative pl-[26px] text-sm ${on ? 'font-bold text-ink' : 'text-[#b6c2be]'}`}>
                  <span
                    className={`absolute left-0 top-[3px] h-3.5 w-3.5 rounded-full ${on ? 'bg-sage-deep' : 'bg-soft'}`}
                  />
                  {label}
                </li>
              )
            })}
          </ol>
          {slow && <p className="text-[12.5px] text-muted">조금 오래 걸리고 있어요</p>}
        </>
      )}

      <aside className="mt-[18px] w-full rounded-xl bg-soft px-4 py-3 text-left">
        <small className="block text-[11px] font-bold text-sage">기다리는 동안 오늘의 표현</small>
        <b className="font-num text-base font-black">Well, let me see…</b>
        <p className="text-xs text-muted">답변 첫마디에 um 대신 생각할 시간을 벌 때</p>
      </aside>

      {/* 결과 화면까지 이어지도록 평소에는 나가는 버튼이 없다. 실패했거나 너무 오래 걸릴 때만 */}
      {(failed || slow) && (
        <Link to="/" replace className={`${secondaryBtn} mt-4 w-full flex-none`}>
          홈으로
        </Link>
      )}
    </section>
  )
}
