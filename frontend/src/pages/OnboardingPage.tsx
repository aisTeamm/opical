// 온보딩: 목표 등급 → 시험일 → 배경 설문 → 자가 평가. 내 정보의 "배경 설문 다시 하기"로도 들어온다
import { useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import type { ProfileOut, SurveyTopic, TargetLevel } from '@/api/types'
import { BackButton, Chip } from '@/components/Page'
import { card, cta } from '@/components/ui'
import { useAuthStore } from '@/features/auth/store'
import { saveProfile, useProfile } from '@/features/practice/api'

const LEVELS: TargetLevel[] = ['IM1', 'IM2', 'IM3', 'IH', 'AL']
const TOPICS: SurveyTopic[] = [
  '학생', '혼자 거주', '카페', '영화', '음악', '조깅',
  '헬스', '국내 여행', '해외 여행', '요리', '공원', '쇼핑',
]
const MIN_TOPICS = 3
const SELF_LEVELS = [
  '단어 몇 개로만 말할 수 있어요',
  '간단한 문장으로 나를 소개할 수 있어요',
  '익숙한 주제는 짧게 말할 수 있어요',
  '일상 주제는 꽤 길게 이어서 말해요',
  '대부분의 주제를 자신 있게 말해요',
  '원어민처럼 자연스럽게 말해요',
]

export default function OnboardingPage() {
  const name = useAuthStore((s) => s.user?.name ?? '')
  const onboarded = useAuthStore((s) => s.user?.onboarded)
  const markOnboarded = useAuthStore((s) => s.markOnboarded)
  // 다시 하기로 들어왔으면 지난 값으로 채워 둔다
  const { data: saved, isPending } = useProfile(!!onboarded)
  if (onboarded && isPending) return null
  return <Steps key={saved ? 'edit' : 'new'} name={name} saved={saved} onDone={markOnboarded} />
}

interface StepsProps {
  name: string
  saved?: ProfileOut
  onDone: () => void
}

function Steps({ name, saved, onDone }: StepsProps) {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [step, setStep] = useState(0)
  const [level, setLevel] = useState<TargetLevel | null>(saved?.target_level ?? null)
  const [examDate, setExamDate] = useState(saved?.exam_date ?? '')
  const [undecided, setUndecided] = useState(saved ? saved.exam_date === null : false)
  const [topics, setTopics] = useState<SurveyTopic[]>(saved?.survey_topics ?? [])
  const [selfLevel, setSelfLevel] = useState<number | null>(saved?.self_level ?? null)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(false)

  const canNext = [
    level !== null,
    undecided || examDate !== '',
    topics.length >= MIN_TOPICS,
    selfLevel !== null,
  ][step]

  const toggleTopic = (t: SurveyTopic) =>
    setTopics((cur) => (cur.includes(t) ? cur.filter((x) => x !== t) : [...cur, t]))

  const finish = async () => {
    if (!level || selfLevel === null) return
    setSaving(true)
    setError(false)
    try {
      await saveProfile({
        target_level: level,
        exam_date: undecided ? null : examDate,
        survey_topics: topics,
        self_level: selfLevel,
      })
      onDone()
      // 고른 주제에 따라 오늘의 문항이 바뀐다
      void queryClient.invalidateQueries({ queryKey: ['profile'] })
      void queryClient.invalidateQueries({ queryKey: ['exams'] })
      queryClient.removeQueries({ queryKey: ['practice', 'today'] })
      navigate('/', { replace: true })
    } catch {
      setError(true)
      setSaving(false)
    }
  }

  return (
    <section className="flex min-h-dvh flex-col px-[22px] pb-8 pt-6">
      <header className="mb-6 flex min-h-10 items-center gap-2.5">
        {step > 0 && (
          <BackButton onClick={() => setStep(step - 1)} label="이전" />
        )}
        <span className="ml-auto flex gap-1.5" aria-label={`${step + 1} / 4단계`}>
          {[0, 1, 2, 3].map((i) => (
            <i key={i} className={`h-2 w-2 rounded-full ${i <= step ? 'bg-sage' : 'bg-track'}`} />
          ))}
        </span>
      </header>

      {step === 0 && (
        <>
          <Title sub="연습 피드백과 모의고사 결과를 이 등급 기준으로 보여 줘요">
            {name ? `${name}님, 반가워요!` : '반가워요!'}
            <br />
            목표 등급은 무엇인가요?
          </Title>
          <div className="mt-6 grid grid-cols-5 gap-2">
            {LEVELS.map((l) => (
              <button
                key={l}
                onClick={() => setLevel(l)}
                aria-pressed={level === l}
                className={`rounded-xl py-4 font-num text-lg font-black ${
                  level === l ? 'bg-sage text-white' : `${card} text-ink`
                }`}
              >
                {l}
              </button>
            ))}
          </div>
        </>
      )}

      {step === 1 && (
        <>
          <Title sub="홈과 MY에 시험까지 남은 날을 보여 줘요">시험은 언제 봐요?</Title>
          <input
            type="date"
            value={examDate}
            disabled={undecided}
            onChange={(e) => setExamDate(e.target.value)}
            className={`${card} mt-6 w-full px-4 py-3.5 text-base disabled:opacity-40`}
          />
          <button onClick={() => setUndecided((v) => !v)} aria-pressed={undecided} className="mt-3 self-start">
            <Chip on={undecided}>아직 안 정했어요</Chip>
          </button>
        </>
      )}

      {step === 2 && (
        <>
          <Title sub={`실제 OPIc처럼 고른 주제에서 연습 문항이 나와요 · ${MIN_TOPICS}개 이상`}>
            어떤 이야기를 할 수 있어요?
          </Title>
          <div className="mt-6 flex flex-wrap gap-2">
            {TOPICS.map((t) => (
              <button key={t} onClick={() => toggleTopic(t)} aria-pressed={topics.includes(t)}>
                <span
                  className={`inline-block rounded-full px-4 py-2.5 text-sm font-bold ${
                    topics.includes(t) ? 'bg-sage text-white' : 'border border-line bg-white'
                  }`}
                >
                  {t}
                </span>
              </button>
            ))}
          </div>
          <p className="mt-4 text-[12.5px] text-muted">{topics.length}개 골랐어요</p>
        </>
      )}

      {step === 3 && (
        <>
          <Title sub="문항 난이도와 피드백 수준을 맞추는 데 써요">지금 영어 말하기는 어느 정도예요?</Title>
          <div className="mt-5 flex flex-col gap-2">
            {SELF_LEVELS.map((text, i) => (
              <button
                key={text}
                onClick={() => setSelfLevel(i + 1)}
                aria-pressed={selfLevel === i + 1}
                className={`flex items-center gap-3 rounded-xl px-4 py-3 text-left text-sm ${
                  selfLevel === i + 1 ? 'bg-sage text-white' : `${card}`
                }`}
              >
                <b className="font-num text-base font-black">{i + 1}</b>
                {text}
              </button>
            ))}
          </div>
        </>
      )}

      <div className="mt-auto pt-6">
        {error && <p className="mb-2 text-center text-[12.5px] font-bold text-alert">저장하지 못했어요. 다시 눌러 주세요.</p>}
        <button
          className={cta}
          disabled={!canNext || saving}
          onClick={() => (step < 3 ? setStep(step + 1) : void finish())}
        >
          {step < 3 ? '다음' : saving ? '저장하는 중…' : '시작하기'}
        </button>
      </div>
    </section>
  )
}

function Title({ children, sub }: { children: React.ReactNode; sub: string }) {
  return (
    <>
      <h1 className="text-[22px] font-black leading-snug">{children}</h1>
      <p className="mt-2 text-[13px] text-muted">{sub}</p>
    </>
  )
}
