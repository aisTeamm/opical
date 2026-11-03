import { render, screen } from '@testing-library/react'
import { GradeBadge } from '@/components/GradeBadge'

describe('GradeBadge', () => {
  it('예상 등급에는 "예상 수준" 라벨을 붙인다 (절대 규칙 5)', () => {
    render(<GradeBadge grade="IM3" variant="predicted" />)
    expect(screen.getByText('예상 수준')).toBeInTheDocument()
    expect(screen.getByText('IM3')).toBeInTheDocument()
  })
})
