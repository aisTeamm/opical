// MY · 내 정보 (시연용 고정 데이터)
import { Chip, PageHeader, SectionTitle } from '@/components/Page'
import { card, secondaryBtn } from '@/components/ui'

const SURVEY = ['학생', '혼자 거주', '카페', '영화', '음악', '조깅', '헬스', '국내 여행', '해외 여행', '요리', '공원', '쇼핑']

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
  return (
    <section>
      <PageHeader title="내 정보" />
      <Rows
        rows={[
          ['목표 등급', 'IH'],
          ['시험 예정일', '11월 20일'],
          ['자가 평가', '4단계'],
        ]}
      />
      <SectionTitle hint="모의고사 콤보 주제가 여기서 나와요">배경 설문</SectionTitle>
      <div className="my-3 flex flex-wrap gap-2">
        {SURVEY.map((t) => (
          <Chip key={t} on>
            {t}
          </Chip>
        ))}
      </div>
      <button className={`${secondaryBtn} w-full`}>배경 설문 다시 하기</button>
      <SectionTitle>데이터</SectionTitle>
      <Rows
        rows={[
          ['녹음 파일 관리', '›'],
          ['녹음 전체 삭제', <span key="delete" className="text-alert">삭제</span>],
        ]}
      />
    </section>
  )
}
