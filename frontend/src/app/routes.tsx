import { lazy, Suspense, type ReactNode } from 'react'
import { createBrowserRouter } from 'react-router'
import { AppShell } from '@/app/AppShell'
import { RequireAuth } from '@/app/RequireAuth'

const LoginPage = lazy(() => import('@/pages/LoginPage'))
const KakaoCallbackPage = lazy(() => import('@/pages/KakaoCallbackPage'))
const OnboardingPage = lazy(() => import('@/pages/OnboardingPage'))
const HomePage = lazy(() => import('@/pages/HomePage'))
const MockReadyPage = lazy(() => import('@/pages/MockReadyPage'))
const AnalyzingPage = lazy(() => import('@/pages/AnalyzingPage'))
const ResultPage = lazy(() => import('@/pages/ResultPage'))
const MockResultPage = lazy(() => import('@/pages/MockResultPage'))
const RecordMockPage = lazy(() => import('@/pages/RecordMockPage'))
const CartonPage = lazy(() => import('@/pages/CartonPage'))
const ExamPage = lazy(() => import('@/pages/ExamPage'))
const RecordingsPage = lazy(() => import('@/pages/RecordingsPage'))
const InfoPage = lazy(() => import('@/pages/InfoPage'))
const SettingsPage = lazy(() => import('@/pages/SettingsPage'))
const ExpressionsPage = lazy(() => import('@/pages/ExpressionsPage'))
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
      // 탭바 없는 화면: 온보딩, 문항 진행, 분석 대기
      { path: '/onboarding', element: s(<OnboardingPage />) },
      { path: '/practice/run', element: s(<PracticeRunPage />) },
      { path: '/analyze/:attemptId', element: s(<AnalyzingPage />) },
      {
        element: <AppShell />,
        children: [
          { path: '/', element: s(<HomePage />) },
          { path: '/result/:attemptId', element: s(<ResultPage />) },
          { path: '/practice', element: s(<PracticePage />) },
          // 아래는 시연용 고정 데이터 화면
          { path: '/mock/ready', element: s(<MockReadyPage />) },
          { path: '/mock/result', element: s(<MockResultPage />) },
          { path: '/records', element: s(<RecordsPage />) },
          { path: '/records/mock', element: s(<RecordMockPage />) },
          { path: '/records/question', element: s(<RecordDetailPage />) },
          { path: '/studies', element: s(<StudyListPage />) },
          { path: '/studies/new', element: s(<StudyCreatePage />) },
          { path: '/studies/:studyId', element: s(<StudyDetailPage />) },
          { path: '/me', element: s(<MyPage />) },
          { path: '/me/carton', element: s(<CartonPage />) },
          { path: '/me/exam', element: s(<ExamPage />) },
          { path: '/me/recordings', element: s(<RecordingsPage />) },
          { path: '/me/info', element: s(<InfoPage />) },
          { path: '/me/settings', element: s(<SettingsPage />) },
          { path: '/expressions', element: s(<ExpressionsPage />) },
        ],
      },
    ],
  },
])
