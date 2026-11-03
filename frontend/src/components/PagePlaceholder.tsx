interface Props {
  id: string
  title: string
}

// 스캐폴딩용 임시 화면. 각 화면을 구현하면서 교체한다.
export function PagePlaceholder({ id, title }: Props) {
  return (
    <section className="space-y-2">
      <p className="text-sm font-medium text-brand-700">{id}</p>
      <h1 className="text-2xl font-bold">{title}</h1>
      <p className="text-gray-500">docs/UI_SPEC.md의 {id} 명세를 보고 구현하세요.</p>
    </section>
  )
}
