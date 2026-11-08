// 홈. ponytail: 둥지·다이얼·알 놓기는 2일차에. 지금은 오늘의 연습으로 가는 버튼만.
import { Link } from 'react-router'
import { useAuthStore } from '@/features/auth/store'

export default function HomePage() {
  const name = useAuthStore((s) => s.user?.name)
  return (
    <section className="space-y-4">
      <b className="block text-[17px]">안녕, {name}님</b>
      <Link
        to="/practice/run"
        className="flex items-center justify-between rounded-xl bg-sage px-5 py-4 text-white"
      >
        <span>
          <small className="block text-xs font-bold opacity-85">오늘의 연습</small>
          <b className="text-[21px] font-black">한 문항 말해 볼까요?</b>
        </span>
        <i className="grid h-[46px] w-[46px] place-items-center rounded-full bg-white/15 not-italic">→</i>
      </Link>
    </section>
  )
}
