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
export type SubmitResponse = Schemas['SubmitResponse']
export type AttemptOut = Schemas['AttemptOut']
export type HomeOut = Schemas['HomeOut']
export type AnalyzeResult = Schemas['AnalyzeResult']
export type Word = Schemas['Word']
export type Correction = Schemas['Correction']
export type CartonOut = Schemas['CartonOut']
export type EggOut = Schemas['EggOut']
export type ProfileIn = Schemas['ProfileIn']
export type ProfileOut = Schemas['ProfileOut']
export type SurveyTopic = ProfileIn['survey_topics'][number]
export type TargetLevel = ProfileIn['target_level']
export type PreviousTry = Schemas['PreviousTry']
export type ExpressionOut = Schemas['ExpressionOut']
export type ExpressionDay = Schemas['ExpressionDay']
export type RecordItem = Schemas['RecordItem']
export type ExamStatus = Schemas['ExamStatus']
export type ExamOut = Schemas['ExamOut']
export type ExamIn = Schemas['ExamIn']
export type ExamPatch = Schemas['ExamPatch']
export type ResultLevel = NonNullable<ExamPatch['result_level']>
