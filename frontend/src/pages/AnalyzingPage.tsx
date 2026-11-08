// 분석 대기. ponytail: 지금은 업로드 확인용 임시 화면. 2일차에 상태 조회(2초마다)와 결과 이동을 붙인다.
import { Link, useParams } from 'react-router'

export default function AnalyzingPage() {
  const { attemptId } = useParams()
  return (
    <section className="flex min-h-full flex-col items-center justify-center gap-3 px-6 text-center">
      <b className="text-xl font-black">녹음을 올렸어요</b>
      <p className="text-sm text-muted">분석 화면은 아직 만드는 중이에요</p>
      <p className="font-num text-xs text-faint">{attemptId}</p>
      <Link to="/" replace className="mt-4 rounded-xl bg-sage px-6 py-3 font-black text-white">
        홈으로
      </Link>
    </section>
  )
}
