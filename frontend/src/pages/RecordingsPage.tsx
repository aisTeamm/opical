// 내 녹음 관리: 목록·듣기·하나 지우기·전체 지우기.
// 녹음은 서버(S3)에만 있고 기기에는 저장하지 않는다. 지우면 S3 파일을 지우고 받아쓰기·피드백은 남는다
import { useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import type { RecordingItem } from '@/api/types'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { PlayButton } from '@/components/Expression'
import { PageHeader } from '@/components/Page'
import { card, secondaryBtn } from '@/components/ui'
import { deleteRecordings, useRecordings } from '@/features/practice/api'
import { dayLabel } from '@/lib/date'

const length = (sec: number | null) => {
  const s = Math.round(sec ?? 0)
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}

export default function RecordingsPage() {
  const queryClient = useQueryClient()
  const { data = [], isPending } = useRecordings()
  // 지울 대상: 녹음 하나 또는 'all'
  const [target, setTarget] = useState<RecordingItem | 'all' | null>(null)
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState<string | null>(null)

  const confirmDelete = async () => {
    if (!target) return
    setBusy(true)
    try {
      const { deleted } = await deleteRecordings(target === 'all' ? undefined : target.attempt_id)
      setDone(target === 'all' ? `녹음 ${deleted}개를 지웠어요` : '녹음을 지웠어요')
      await queryClient.invalidateQueries({ queryKey: ['recordings'] })
      void queryClient.invalidateQueries({ queryKey: ['attempt'] }) // 결과 화면의 재생 버튼
    } finally {
      setBusy(false)
      setTarget(null)
    }
  }

  return (
    <section>
      <PageHeader title="녹음 파일 관리" />
      <p className="mb-3 text-xs leading-relaxed text-muted">
        녹음은 서버에만 보관되고 기기에는 저장되지 않아요. 지우면 녹음 파일은 완전히 사라지고, 받아 적힌 답변과 피드백은
        기록에 남아요.
      </p>
      {done && <p className="mb-3 rounded-xl bg-soft px-4 py-2.5 text-center text-[13px] font-bold text-sage">{done}</p>}
      {isPending && <p className="p-6 text-center text-sm text-muted">불러오는 중…</p>}
      {!isPending && data.length === 0 && <p className="py-8 text-center text-sm text-muted">보관 중인 녹음이 없어요</p>}

      {data.map((r) => (
        <div key={r.attempt_id} className={`${card} mb-2.5 flex items-center gap-3 px-4 py-3`}>
          <PlayButton url={r.audio_url} size={34} />
          <div className="min-w-0 flex-1">
            <b className="block text-sm">
              {r.question_topic} · {r.question_type}
            </b>
            <em className="text-[11.5px] not-italic text-muted">
              {dayLabel(r.local_date)} · {length(r.duration_sec)}
            </em>
          </div>
          <button onClick={() => setTarget(r)} className="flex-none px-2 py-1 text-[12.5px] font-bold text-alert">
            삭제
          </button>
        </div>
      ))}

      {data.length > 0 && (
        <button onClick={() => setTarget('all')} className={`${secondaryBtn} mt-3 block w-full text-alert`}>
          녹음 전체 삭제
        </button>
      )}

      {target && (
        <ConfirmDialog
          title={target === 'all' ? `녹음 ${data.length}개를 모두 지울까요?` : '이 녹음을 지울까요?'}
          body="지운 녹음은 되돌릴 수 없어요. 받아 적힌 답변과 피드백은 남아요."
          confirmLabel={busy ? '지우는 중…' : '지우기'}
          cancelLabel="취소"
          busy={busy}
          onConfirm={() => void confirmDelete()}
          onCancel={() => setTarget(null)}
        />
      )}
    </section>
  )
}
