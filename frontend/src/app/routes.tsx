import { lazy, Suspense, type ReactNode } from 'react'
import { createBrowserRouter } from 'react-router'
import { AppShell } from '@/app/AppShell'
import { RequireAuth } from '@/app/RequireAuth'

// 화면 경로는 docs/UI_SPEC.md §1 표와 1:1
const LoginPage = lazy(() => import('@/pages/LoginPage'))
const SignupPage = lazy(() => import('@/pages/SignupPage'))
const OnboardingPage = lazy(() => import('@/pages/OnboardingPage'))
const SurveyPage = lazy(() => import('@/pages/SurveyPage'))
const HomePage = lazy(() => import('@/pages/HomePage'))
const MockReadyPage = lazy(() => import('@/pages/MockReadyPage'))
const MockExamPage = lazy(() => import('@/pages/MockExamPage'))
const AnalyzingPage = lazy(() => import('@/pages/AnalyzingPage'))
const SessionResultPage = lazy(() => import('@/pages/SessionResultPage'))
const AnswerFeedbackPage = lazy(() => import('@/pages/AnswerFeedbackPage'))
const RecordsPage = lazy(() => import('@/pages/RecordsPage'))
const RecordDetailPage = lazy(() => import('@/pages/RecordDetailPage'))
const PracticePage = lazy(() => import('@/pages/PracticePage'))
const StudyListPage = lazy(() => import('@/pages/StudyListPage'))
const StudyDetailPage = lazy(() => import('@/pages/StudyDetailPage'))
const StudyCreatePage = lazy(() => import('@/pages/StudyCreatePage'))
const MyPage = lazy(() => import('@/pages/MyPage'))

const s = (node: ReactNode) => <Suspense fallback={null}>{node}</Suspense>

export const router = createBrowserRouter([
  { path: '/login', element: s(<LoginPage />) },
  { path: '/signup', element: s(<SignupPage />) },
  {
    element: <RequireAuth />,
    children: [
      { path: '/onboarding', element: s(<OnboardingPage />) },
      { path: '/survey', element: s(<SurveyPage />) },
      // 몰입 모드: 내비게이션 없음 (UI_SPEC §0-1)
      { path: '/mock/:sessionId', element: s(<MockExamPage />) },
      {
        element: <AppShell />,
        children: [
          { path: '/', element: s(<HomePage />) },
          { path: '/mock/ready', element: s(<MockReadyPage />) },
          { path: '/sessions/:sessionId/analyzing', element: s(<AnalyzingPage />) },
          { path: '/sessions/:sessionId/result', element: s(<SessionResultPage />) },
          { path: '/answers/:answerId', element: s(<AnswerFeedbackPage />) },
          { path: '/records', element: s(<RecordsPage />) },
          { path: '/records/:sessionId', element: s(<RecordDetailPage />) },
          { path: '/practice', element: s(<PracticePage />) },
          { path: '/practice/:questionId', element: s(<PracticePage />) },
          { path: '/studies', element: s(<StudyListPage />) },
          { path: '/studies/new', element: s(<StudyCreatePage />) },
          { path: '/studies/:studyId', element: s(<StudyDetailPage />) },
          { path: '/me', element: s(<MyPage />) },
        ],
      },
    ],
  },
])
