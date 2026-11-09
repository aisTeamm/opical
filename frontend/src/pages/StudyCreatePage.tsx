// 스터디 만들기: 만든 사람은 바로 멤버가 된다
import { useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import type { TargetLevel } from '@/api/types'
import { Chip, PageHeader } from '@/components/Page'
import { cta } from '@/components/ui'
import { createStudy } from '@/features/practice/api'

const field = 'mt-2 block w-full rounded-2xl bg-soft px-4 py-[13px] text-[13px] font-normal'
const label = 'mt-4 block text-[13px] font-bold'

function Pick<T extends string | number>({ items, value, onPick, show = String }: {
  items: T[]
  value: T
  onPick: (v: T) => void
  show?: (v: T) => string
}) {
  return (
    <div className="my-3 flex flex-wrap gap-2 px-0.5 py-1">
      {items.map((v) => (
        <button key={v} onClick={() => onPick(v)} aria-pressed={v === value}>
          <Chip on={v === value}>{show(v)}</Chip>
        </button>
      ))}
    </div>
  )
}

export default function StudyCreatePage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [name, setName] = useState('')
  const [target, setTarget] = useState<TargetLevel>('IH')
  const [examDate, setExamDate] = useState('')
  const [capacity, setCapacity] = useState(6)
  const [goal, setGoal] = useState(4)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(false)

  const submit = async () => {
    setSaving(true)
    setError(false)
    try {
      const s = await createStudy({
        name: name.trim(),
        target_level: target,
        exam_date: examDate || null,
        capacity,
        weekly_goal: goal,
      })
      await queryClient.invalidateQueries({ queryKey: ['studies'] })
      navigate(`/studies/${s.id}`, { replace: true })
    } catch {
      setError(true)
      setSaving(false)
    }
  }

  return (
    <section>
      <PageHeader title="스터디 만들기" />
      <label className={label}>
        스터디 이름
        <input className={field} placeholder="예: IH 정복반" maxLength={30} value={name} onChange={(e) => setName(e.target.value)} />
      </label>
      <p className={label}>목표 등급</p>
      <Pick<TargetLevel> items={['IM1', 'IM2', 'IM3', 'IH', 'AL']} value={target} onPick={setTarget} />
      <label className={label}>
        시험 예정일 <small className="ml-1.5 font-normal text-muted">비워 두면 상시</small>
        <input type="date" className={field} value={examDate} onChange={(e) => setExamDate(e.target.value)} />
      </label>
      <p className={label}>인원</p>
      <Pick items={[4, 6, 8]} value={capacity} onPick={setCapacity} show={(n) => `${n}명`} />
      <p className={label}>
        주간 인증 목표 <small className="ml-1.5 font-normal text-muted">그날 알을 놓으면 자동 인증</small>
      </p>
      <Pick items={[3, 4, 5]} value={goal} onPick={setGoal} show={(n) => `주 ${n}일`} />
      <p className="mt-3 text-[11.5px] text-muted">녹음 답변은 스터디에 공유되지 않아요. 알(연습한 날)만 보여요.</p>
      <button className={`${cta} mt-4`} disabled={name.trim().length < 2 || saving} onClick={() => void submit()}>
        {saving ? '만드는 중…' : '스터디 만들기'}
      </button>
      {error && <p className="mt-2 text-center text-[12.5px] font-bold text-alert">만들지 못했어요. 다시 눌러 주세요.</p>}
    </section>
  )
}
