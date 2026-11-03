// 생성된 타입(schema.d.ts)의 별칭만 둔다. 타입을 직접 작성하지 않는다 (CLAUDE.md 코딩 컨벤션).
// schema.d.ts 갱신: npm run gen:api
import type { components } from '@/api/schema'

type Schemas = components['schemas']

export type Grade = Schemas['Grade']
export type UserMe = Schemas['UserMe']
export type AuthResponse = Schemas['AuthResponse']
export type TokenResponse = Schemas['TokenResponse']
export type LoginRequest = Schemas['LoginRequest']
export type SignupRequest = Schemas['SignupRequest']
export type ErrorResponse = Schemas['ErrorResponse']
