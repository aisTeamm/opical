// 생성된 타입(schema.d.ts)의 별칭만 둔다. 타입을 직접 작성하지 않는다.
// schema.d.ts 갱신: npm run gen:api
import type { components } from '@/api/schema'

type Schemas = components['schemas']

export type UserMe = Schemas['UserMe']
export type AuthResponse = Schemas['AuthResponse']
export type KakaoLoginRequest = Schemas['KakaoLoginRequest']
export type ErrorResponse = Schemas['ErrorResponse']
export type QuestionOut = Schemas['QuestionOut']
export type CreateAttemptRequest = Schemas['CreateAttemptRequest']
export type CreateAttemptResponse = Schemas['CreateAttemptResponse']
