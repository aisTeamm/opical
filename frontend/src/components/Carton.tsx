// 달걀판 30칸 (6 × 5). MY 내 공간 그림과 판 펼쳐 보기가 같이 쓴다
import type { EggOut } from '@/api/types'
import { shortDate } from '@/lib/date'

const EGG = 'M50 5C77 5 94 50 94 74C94 100 74 116 50 116C26 116 6 100 6 74C6 50 23 5 50 5Z'

export function EggShape({ x, y, scale, stamp }: { x: number; y: number; scale: number; stamp?: string | null }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${scale})`}>
      <path d={EGG} fill="#F2DDBF" />
      <ellipse cx="32" cy="34" rx="8" ry="15" fill="#fff" opacity=".8" transform="rotate(22 32 34)" />
      {stamp && (
        <text x="50" y="96" textAnchor="middle" fontFamily="Nunito" fontWeight="900" fontSize="22" fill="#2F6A68">
          {stamp}
        </text>
      )}
    </g>
  )
}

/** 판 펼쳐 보기: 칸마다 날짜, 모의고사 날은 도장 */
export function BigCarton({ eggs }: { eggs: EggOut[] }) {
  return (
    <svg className="h-auto w-full" viewBox="0 0 310 330" aria-label={`판에 알 ${eggs.length}개`}>
      {Array.from({ length: 30 }, (_, i) => {
        const cx = 30 + (i % 6) * 50
        const cy = 42 + Math.floor(i / 6) * 62
        const egg = eggs[i]
        return (
          <g key={i}>
            <ellipse cx={cx} cy={cy} rx="20" ry="13" fill="#E6ECE9" />
            <ellipse cx={cx} cy={cy + 1} rx="17" ry="10" fill="#DCE4E0" />
            {egg && (
              <>
                <EggShape x={cx - 17} y={cy - 32.4} scale={0.34} stamp={egg.stamp_level} />
                <text x={cx} y={cy + 28} textAnchor="middle" fontSize="9" fill="#7F8C88" fontFamily="Nunito">
                  {shortDate(egg.date)}
                </text>
              </>
            )}
          </g>
        )
      })}
    </svg>
  )
}
