// MY · 판 펼쳐 보기 (실제 알 데이터)
import { BigCarton } from '@/components/Carton'
import { PageHeader, SectionTitle } from '@/components/Page'
import { card } from '@/components/ui'
import { useCarton } from '@/features/practice/api'
import { dday, koreanDate } from '@/lib/date'

const toDate = (iso: string) => new Date(`${iso}T00:00:00`)
// 첫 알부터 마지막 알(30번째)까지 며칠 걸렸는지 (첫날 포함)
const daysTaken = (first: string, last: string) => dday(toDate(last), toDate(first)) + 1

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
            <b className="block text-[13px]">{koreanDate(c.last)} 완성</b>
            <small className="text-[10px]">{daysTaken(c.first, c.last)}일 걸렸어요</small>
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
