// S07 모의고사 진행 — docs/UI_SPEC.md §2 S07
// ⚠️ 절대 규칙 4: 이 화면에서는 질문 텍스트(text_en)를 렌더링하지 않는다. TTS 재생에만 쓴다.
import { PagePlaceholder } from '@/components/PagePlaceholder'

export default function MockExamPage() {
  return <PagePlaceholder id="S07" title="모의고사 진행" />
}
