// 카카오가 돌려보내는 Redirect URI (/auth/kakao?code=...). 코드를 백엔드에 넘겨 JWT를 받는다.
import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router'
import type { AuthResponse, KakaoLoginRequest } from '@/api/types'
import { useAuthStore } from '@/features/auth/store'
import { request } from '@/lib/http'

export default function KakaoCallbackPage() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const login = useAuthStore((s) => s.login)
  const code = params.get('code')
  const [requestFailed, setRequestFailed] = useState(false)
  const failed = !code || requestFailed // 동의 화면에서 취소하면 code 없이 돌아온다
  // 인가 코드는 한 번만 쓸 수 있다. StrictMode에서 effect가 두 번 돌아도 요청은 한 번만.
  const sent = useRef(false)

  useEffect(() => {
    if (!code || sent.current) return
    sent.current = true
    const body: KakaoLoginRequest = { code }
    request<AuthResponse>('/auth/kakao', { method: 'POST', body: JSON.stringify(body) })
      .then((res) => {
        login(res)
        navigate('/', { replace: true })
      })
      .catch(() => setRequestFailed(true))
  }, [code, login, navigate])

  return (
    <section className="flex h-full flex-col items-center justify-center gap-4 text-gray-500">
      {failed ? (
        <>
          <p>카카오 로그인에 실패했어요</p>
          <Link to="/login" replace className="font-bold text-gray-900 underline">
            다시 시도하기
          </Link>
        </>
      ) : (
        <p>로그인하는 중…</p>
      )}
    </section>
  )
}
