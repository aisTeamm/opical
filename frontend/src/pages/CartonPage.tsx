// MY · 판 펼쳐 보기 (실제 알 데이터)
import { BigCarton } from '@/components/Carton'
import { PageHeader, SectionTitle } from '@/components/Page'
import { card } from '@/components/ui'
import { useCarton } from '@/features/practice/api'
import { shortDate } from '@/lib/date'

const SEASON = ['겨울', '겨울', '봄', '봄', '봄', '여름', '여름', '여름', '가을', '가을', '가을', '겨울']
// 판 이름은 마지막 알이 놓인 달의 계절로
const seasonOf = (iso: string) => SEASON[Number(iso.slice(5, 7)) - 1]

export default function CartonPage() {
  const { data } = useCarton()
  const shelf = (data?.shelf ?? []).slice(-2) // 선반에는 최근 판 2개까지
  return (
    <section>
      <PageHeader title="지금 채우는 판" />
      <p className="text-xs leading-relaxed text-muted">
        연습한 날마다 알이 하나씩 놓여요. 도장은 모의고사를 본 날이에요. 판이 다 차면 묶여서 선반에 올라가요.
      </p>
      <div className={`${card} mt-3 px-4 py-3.5`}>
        <BigCarton eggs={data?.eggs ?? []} />
      </div>
      <SectionTitle>선반</SectionTitle>
      <div className={`${card} grid grid-cols-3 gap-2.5 px-4 py-3.5`}>
        {shelf.map((c) => (
          <div
            key={c.first}
            className="rounded-2xl bg-gradient-to-br from-[#f2c79b] to-[#d9a877] px-2 py-3 text-center text-[#5b3e22]"
          >
            <b className="block text-[13px]">{seasonOf(c.last)} 판</b>
            <small className="text-[10px]">
              {shortDate(c.first)} ~ {shortDate(c.last)}
            </small>
          </div>
        ))}
        {Array.from({ length: 3 - shelf.length }, (_, i) => (
          <div key={i} className="grid min-h-14 place-items-center rounded-2xl border-2 border-dashed border-line text-xs text-faint">
            빈자리
          </div>
        ))}
      </div>
    </section>
  )
}
