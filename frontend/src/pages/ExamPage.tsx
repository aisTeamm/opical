// 시험: 등록 → (시험일이 지나면) 결과 입력 → 다음 시험 등록. MY 시험 카드를 누르면 온다
import { useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import type { ResultLevel, TargetLevel } from '@/api/types'
import { examLines } from '@/components/ExamCard'
import { PageHeader, SectionTitle } from '@/components/Page'
import { card, cta } from '@/components/ui'
import { registerExam, updateExam, useExamStatus } from '@/features/practice/api'
import { koreanDate } from '@/lib/date'

const TARGETS: TargetLevel[] = ['IM1', 'IM2', 'IM3', 'IH', 'AL']
const RESULTS: ResultLevel[] = ['NL', 'NM', 'NH', 'IL', 'IM1', 'IM2', 'IM3', 'IH', 'AL']

function LevelGrid<T extends string>({ items, value, onPick }: { items: T[]; value: T | null; onPick: (v: T) => void }) {
  return (
    <div className="grid grid-cols-5 gap-2">
      {items.map((l) => (
        <button
          key={l}
          onClick={() => onPick(l)}
          aria-pressed={value === l}
          className={`rounded-xl py-3 font-num text-[15px] font-black ${value === l ? 'bg-sage text-white' : card}`}
        >
          {l}
        </button>
      ))}
    </div>
  )
}

export default function ExamPage() {
  const queryClient = useQueryClient()
  const { data: s } = useExamStatus()
  const [now] = useState(() => new Date())
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(false)
  // 등록·바꾸기 입력값
  const [date, setDate] = useState('')
  const [target, setTarget] = useState<TargetLevel | null>(null)
  const [result, setResult] = useState<ResultLevel | null>(null)
  const [editing, setEditing] = useState(false)

  if (!s) return <p className="p-10 text-center text-muted">불러오는 중…</p>
  const [small, big, accent] = examLines(s, now)
  const e = s.exam

  const save = async (action: () => Promise<unknown>) => {
    setSaving(true)
    setError(false)
    try {
      await action()
      await queryClient.invalidateQueries({ queryKey: ['exams'] })
      void queryClient.invalidateQueries({ queryKey: ['profile'] })
      setDate('')
      setTarget(null)
      setResult(null)
      setEditing(false)
    } catch {
      setError(true)
    } finally {
      setSaving(false)
    }
  }

  const showRegister = s.state === 'none' || s.state === 'has_result'
  const showEdit = s.state === 'upcoming' && editing

  return (
    <section>
      <PageHeader title="시험" />
      <div className={`${card} px-4 py-4 text-center`}>
        <p className="text-xs font-bold text-muted">{small}</p>
        <b className="my-1 block text-2xl font-black">{big}</b>
        <em className="font-num text-sm font-black not-italic text-alert">{accent}</em>
        {e && <p className="mt-1.5 text-[11.5px] text-muted">목표 {e.target_level}</p>}
      </div>

      {s.state === 'needs_result' && e && (
        <>
          <SectionTitle hint="실제 시험에서 받은 등급을 골라 주세요">받은 등급</SectionTitle>
          <LevelGrid items={RESULTS} value={result} onPick={setResult} />
          <button
            className={`${cta} mt-4`}
            disabled={!result || saving}
            onClick={() => result && void save(() => updateExam(e.id, { result_level: result }))}
          >
            결과 저장하기
          </button>
        </>
      )}

      {s.state === 'upcoming' && e && !editing && (
        <button className="mt-3 w-full text-center text-[13px] font-bold text-sage" onClick={() => setEditing(true)}>
          날짜·목표 바꾸기
        </button>
      )}

      {(showRegister || showEdit) && (
        <>
          <SectionTitle hint={showEdit ? undefined : '지난 시험의 결과를 남길 때는 지난 날짜로 등록해요'}>
            {showEdit ? '날짜·목표 바꾸기' : '다음 시험 등록'}
          </SectionTitle>
          <input
            type="date"
            value={date}
            onChange={(ev) => setDate(ev.target.value)}
            className={`${card} mb-3 w-full px-4 py-3.5 text-base`}
            aria-label="시험 날짜"
          />
          <p className="mb-2 text-[13px] font-bold">목표 등급</p>
          <LevelGrid items={TARGETS} value={target} onPick={setTarget} />
          <button
            className={`${cta} mt-4`}
            disabled={!date || !target || saving}
            onClick={() =>
              date &&
              target &&
              void save(() =>
                showEdit && e
                  ? updateExam(e.id, { exam_date: date, target_level: target })
                  : registerExam({ exam_date: date, target_level: target }),
              )
            }
          >
            {showEdit ? '바꾸기' : '등록하기'}
          </button>
        </>
      )}
      {error && <p className="mt-2 text-center text-[12.5px] font-bold text-alert">저장하지 못했어요. 다시 눌러 주세요.</p>}

      {s.history.length > 0 && (
        <>
          <SectionTitle>지난 시험</SectionTitle>
          <div className={`${card} px-4 py-1`}>
            {s.history.map((h) => (
              <p key={h.id} className="flex items-center justify-between border-b border-track py-3 text-sm last:border-0">
                <span>
                  {koreanDate(h.exam_date)} <small className="ml-1 text-muted">목표 {h.target_level}</small>
                </span>
                <b className={h.result_level ? 'font-num font-black text-sage' : 'text-[12.5px] font-bold text-muted'}>
                  {h.result_level ?? '결과 전'}
                </b>
              </p>
            ))}
          </div>
        </>
      )}
    </section>
  )
}
