// MY · 내 정보 (실제 프로필). 고치기는 온보딩 화면을 다시 거친다
import { Link } from 'react-router'
import { Chip, PageHeader, SectionTitle } from '@/components/Page'
import { card, secondaryBtn } from '@/components/ui'
import { useProfile } from '@/features/practice/api'
import { koreanDate } from '@/lib/date'

function Rows({ rows }: { rows: [string, React.ReactNode][] }) {
  return (
    <div className={`${card} px-4 py-1`}>
      {rows.map(([k, v]) => (
        <p key={k} className="flex items-center justify-between border-b border-track py-3 text-sm last:border-0">
          <span>{k}</span>
          <b className="font-black">{v}</b>
        </p>
      ))}
    </div>
  )
}

export default function InfoPage() {
  const { data: p } = useProfile()
  return (
    <section>
      <PageHeader title="내 정보" />
      <Rows
        rows={[
          ['목표 등급', p?.target_level ?? '…'],
          ['시험 예정일', p ? (p.exam_date ? koreanDate(p.exam_date) : '아직 안 정했어요') : '…'],
          ['자가 평가', p ? `${p.self_level}단계` : '…'],
        ]}
      />
      <SectionTitle hint="연습 문항과 모의고사 콤보 주제가 여기서 나와요">배경 설문</SectionTitle>
      <div className="my-3 flex flex-wrap gap-2">
        {p?.survey_topics.map((t) => (
          <Chip key={t} on>
            {t}
          </Chip>
        ))}
      </div>
      <Link to="/onboarding" className={`${secondaryBtn} block`}>
        목표·설문 다시 하기
      </Link>
      <SectionTitle hint="녹음은 기기에 저장되지 않아요">데이터</SectionTitle>
      <Link to="/me/recordings" className={`${card} flex items-center justify-between px-4 py-3 text-sm`}>
        <span>녹음 파일 관리 · 전체 삭제</span>
        <b>›</b>
      </Link>
    </section>
  )
}
