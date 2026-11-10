// 확인 창: 왼쪽은 되돌릴 수 없는 동작(그만하기·삭제), 오른쪽 초록 버튼은 안전한 쪽(계속하기·취소)
import { card } from '@/components/ui'

interface Props {
  title: string
  body: string
  confirmLabel: string
  cancelLabel: string
  onConfirm: () => void
  onCancel: () => void
  busy?: boolean
}

export function ConfirmDialog({ title, body, confirmLabel, cancelLabel, onConfirm, onCancel, busy = false }: Props) {
  return (
    <div className="fixed inset-0 z-20 mx-auto grid max-w-[430px] place-items-center bg-[#4a3b2c55] p-6">
      <div role="dialog" aria-modal="true" className={`${card} w-full px-5 pb-[18px] pt-6 text-center`}>
        <b className="block text-lg font-black">{title}</b>
        <p className="mb-1.5 mt-2 text-[13.5px] text-muted">{body}</p>
        <div className="mt-3 flex gap-2.5">
          <button className={`${card} flex-1 py-3.5 text-[15px] font-black disabled:opacity-50`} onClick={onConfirm} disabled={busy}>
            {confirmLabel}
          </button>
          <button className="flex-1 rounded-xl bg-sage py-3.5 text-[15px] font-black text-white" onClick={onCancel}>
            {cancelLabel}
          </button>
        </div>
      </div>
    </div>
  )
}
