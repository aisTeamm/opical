import { lazy, Suspense, type ReactNode } from 'react'
import { createBrowserRouter } from 'react-router'
import { AppShell } from '@/app/AppShell'
import { RequireAuth } from '@/app/RequireAuth'

const LoginPage = lazy(() => import('@/pages/LoginPage'))
const KakaoCallbackPage = lazy(() => import('@/pages/KakaoCallbackPage'))
const HomePage = lazy(() => import('@/pages/HomePage'))
const MockReadyPage = lazy(() => import('@/pages/MockReadyPage'))
const MockExamPage = lazy(() => import('@/pages/MockExamPage'))
const AnalyzingPage = lazy(() => import('@/pages/AnalyzingPage'))
const ResultPage = lazy(() => import('@/pages/ResultPage'))
const SessionResultPage = lazy(() => import('@/pages/SessionResultPage'))
const AnswerFeedbackPage = lazy(() => import('@/pages/AnswerFeedbackPage'))
const RecordsPage = lazy(() => import('@/pages/RecordsPage'))
const RecordDetailPage = lazy(() => import('@/pages/RecordDetailPage'))
const PracticePage = lazy(() => import('@/pages/PracticePage'))
const PracticeRunPage = lazy(() => import('@/pages/PracticeRunPage'))
const StudyListPage = lazy(() => import('@/pages/StudyListPage'))
const StudyDetailPage = lazy(() => import('@/pages/StudyDetailPage'))
const StudyCreatePage = lazy(() => import('@/pages/StudyCreatePage'))
const MyPage = lazy(() => import('@/pages/MyPage'))

const s = (node: ReactNode) => <Suspense fallback={null}>{node}</Suspense>

export const router = createBrowserRouter([
  { path: '/login', element: s(<LoginPage />) },
  { path: '/auth/kakao', element: s(<KakaoCallbackPage />) }, // 카카오 Redirect URI
  {
    element: <RequireAuth />,
    children: [
      // 탭바 없는 화면: 문항 진행, 분석 대기, 모의고사 진행
      { path: '/practice/run', element: s(<PracticeRunPage />) },
      { path: '/analyze/:attemptId', element: s(<AnalyzingPage />) },
      { path: '/mock/:sessionId', element: s(<MockExamPage />) },
      {
        element: <AppShell />,
        children: [
          { path: '/', element: s(<HomePage />) },
          { path: '/result/:attemptId', element: s(<ResultPage />) },
          { path: '/mock/ready', element: s(<MockReadyPage />) },
          { path: '/sessions/:sessionId/result', element: s(<SessionResultPage />) },
          { path: '/answers/:answerId', element: s(<AnswerFeedbackPage />) },
          { path: '/records', element: s(<RecordsPage />) },
          { path: '/records/:sessionId', element: s(<RecordDetailPage />) },
          { path: '/practice', element: s(<PracticePage />) },
          { path: '/studies', element: s(<StudyListPage />) },
          { path: '/studies/new', element: s(<StudyCreatePage />) },
          { path: '/studies/:studyId', element: s(<StudyDetailPage />) },
          { path: '/me', element: s(<MyPage />) },
        ],
      },
    ],
  },
])
