// 둥지 그림 (프로토타입 SVG). egg: 없음 / 놓여 있음 / 지금 떨어지는 중
import { useId } from 'react'

interface Props {
  egg?: 'none' | 'shown' | 'drop'
  className?: string
  /** 다른 SVG 안에 넣을 때는 CSS 대신 크기를 직접 준다 */
  width?: number
  height?: number
}

export function Nest({ egg = 'none', className = 'h-[148px] w-[158px]', width, height }: Props) {
  const id = useId().replace(/:/g, '') // 그라디언트 id가 화면에 둘 이상 있어도 겹치지 않게
  return (
    <svg viewBox="0 0 160 150" width={width} height={height} className={`overflow-visible ${className}`} aria-hidden>
      <defs>
        <radialGradient id={`${id}eg`} cx="36%" cy="28%" r="78%">
          <stop offset="0" stopColor="#FFFDF8" />
          <stop offset=".55" stopColor="#F7E6CC" />
          <stop offset="1" stopColor="#D8B88C" />
        </radialGradient>
        <linearGradient id={`${id}ng`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#C79A6A" />
          <stop offset="1" stopColor="#8E6440" />
        </linearGradient>
      </defs>
      <ellipse cx="80" cy="140" rx="60" ry="7" fill="#7A5A3A" opacity=".18" />
      <ellipse cx="80" cy="110" rx="62" ry="20" fill="#7E5634" />
      {egg !== 'none' && (
        <g className={egg === 'drop' ? 'egg-drop' : undefined}>
          <g transform="translate(35,8) scale(.9)">
            <path d="M50 5C77 5 94 50 94 74C94 100 74 116 50 116C26 116 6 100 6 74C6 50 23 5 50 5Z" fill={`url(#${id}eg)`} />
            <ellipse cx="32" cy="34" rx="8" ry="15" fill="#fff" opacity=".8" transform="rotate(22 32 34)" />
            <circle cx="38" cy="76" r="4" fill="#5B4632" />
            <circle cx="62" cy="76" r="4" fill="#5B4632" />
            <circle cx="39.5" cy="74.5" r="1.3" fill="#fff" />
            <circle cx="63.5" cy="74.5" r="1.3" fill="#fff" />
            <ellipse cx="28" cy="86" rx="7" ry="4" fill="#F4A08A" opacity=".55" />
            <ellipse cx="72" cy="86" rx="7" ry="4" fill="#F4A08A" opacity=".55" />
            <path d="M46 84 Q50 88 54 84" stroke="#5B4632" strokeWidth="2.6" fill="none" strokeLinecap="round" />
          </g>
        </g>
      )}
      <path d="M18 110 Q20 140 80 142 Q140 140 142 110 Q118 128 80 128 Q42 128 18 110Z" fill={`url(#${id}ng)`} />
      <path d="M24 118 Q80 138 136 118" stroke="#7E5634" strokeWidth="3" fill="none" strokeLinecap="round" />
      <path d="M30 128 Q80 146 130 126" stroke="#7E5634" strokeWidth="2.6" fill="none" strokeLinecap="round" />
      <path d="M22 113 Q60 126 104 124" stroke="#E2B887" strokeWidth="2.4" fill="none" strokeLinecap="round" />
      <path d="M60 134 Q100 136 134 120" stroke="#E2B887" strokeWidth="2" fill="none" strokeLinecap="round" />
      <path d="M16 108 L6 102 M142 110 L154 104 M134 124 L148 126" stroke="#8E6440" strokeWidth="3" strokeLinecap="round" />
    </svg>
  )
}
