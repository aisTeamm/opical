import { Navigate } from 'react-router'
import { useAuthStore } from '@/features/auth/store'
import { API_BASE } from '@/lib/http'

export default function LoginPage() {
  const status = useAuthStore((s) => s.status)
  if (status === 'authenticated') return <Navigate to="/" replace />

  return (
    <section className="mx-auto flex h-full max-w-[430px] flex-col items-center justify-center gap-6 px-4">
      <h1 className="text-3xl font-black">오픽알</h1>
      <p className="text-gray-500">하루 한 문항, 둥지에 알을 놓아 봐요</p>
      {/* 백엔드가 카카오 로그인 주소로 보내 준다 (REST API 키를 프론트에 두지 않음) */}
      <a
        href={`${API_BASE}/auth/kakao/start`}
        className="w-full rounded-xl bg-[#FEE500] py-4 text-center font-bold text-black/85"
      >
        카카오로 시작하기
      </a>
    </section>
  )
}
