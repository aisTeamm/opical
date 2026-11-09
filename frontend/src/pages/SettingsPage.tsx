// MY · 설정. 로그아웃만 실제로 동작한다
import { useNavigate } from 'react-router'
import { PageHeader } from '@/components/Page'
import { card } from '@/components/ui'
import { useAuthStore } from '@/features/auth/store'

const row = 'flex w-full items-center justify-between border-b border-track py-3 text-left text-sm last:border-0'

function Toggle() {
  return (
    <span className="relative h-6 w-11 rounded-full bg-soft" aria-hidden>
      <i className="absolute right-[3px] top-[3px] h-[18px] w-[18px] rounded-full bg-sage" />
    </span>
  )
}

export default function SettingsPage() {
  const logout = useAuthStore((s) => s.logout)
  const navigate = useNavigate()

  return (
    <section>
      <PageHeader title="설정" />
      <div className={`${card} mb-3.5 px-4 py-1`}>
        <p className={row}>
          <span>연습 알림</span>
          <Toggle />
        </p>
        <p className={row}>
          <span>알림 시간</span>
          <b className="font-black">매일 저녁 9시</b>
        </p>
        <p className={row}>
          <span>스터디 댓글 알림</span>
          <Toggle />
        </p>
      </div>
      <div className={`${card} mb-3.5 px-4 py-1`}>
        {/* AI 서버가 받아쓰기·피드백에 OpenAI를 쓴다 (Azure는 기본으로 꺼짐) */}
        {['녹음과 답변 텍스트는 OpenAI로 전송돼요', '이용약관 · 개인정보 처리방침'].map((t) => (
          <p key={t} className={row}>
            <span>{t}</span>
            <b>›</b>
          </p>
        ))}
      </div>
      <div className={`${card} px-4 py-1`}>
        <button
          className={row}
          onClick={() => {
            logout()
            navigate('/login', { replace: true })
          }}
        >
          <span>로그아웃</span>
          <b>›</b>
        </button>
      </div>
    </section>
  )
}
