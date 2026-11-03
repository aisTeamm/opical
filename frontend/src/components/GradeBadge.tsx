import type { Grade } from '@/api/types'

interface Props {
  grade: Grade
  variant: 'predicted' | 'target' | 'actual'
}

const LABEL: Record<Props['variant'], string> = {
  predicted: '예상 수준', // 절대 규칙 5: 예상 등급에는 항상 "예상 수준" 라벨
  target: '목표',
  actual: '실제',
}

const STYLE: Record<Props['variant'], string> = {
  predicted: 'bg-brand-100 text-brand-700',
  target: 'bg-gray-100 text-gray-700',
  actual: 'bg-emerald-100 text-emerald-700',
}

export function GradeBadge({ grade, variant }: Props) {
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-sm font-semibold ${STYLE[variant]}`}>
      <span className="text-xs font-medium">{LABEL[variant]}</span>
      {grade}
    </span>
  )
}
