# Research: Azure 비활성화 + 데모 모델 전환

**Feature**: [spec.md](./spec.md) | **Date**: 2026-11-09

## R1. OpenAI 받아쓰기 모델과 단어 시각

- **Findings**: API 레퍼런스의 transcription 모델: `gpt-transcribe`, `gpt-4o-transcribe`, `gpt-4o-mini-transcribe`
  (+ 2025-12-15 스냅샷), `whisper-1`, `gpt-4o-transcribe-diarize`. speech-to-text 가이드는
  `timestamp_granularities[]`가 whisper-1 전용이며 whisper-1은 deprecated(2027-02-26까지)라고 적고 있다.
  레퍼런스 문구는 다른 모델도 가능해 보이게 적혀 있어 공식 문서끼리 상충한다. 신규 범용 받아쓰기에는
  `gpt-transcribe` 권장.
- **Decision**: 단어 시각에 의존하지 않는다(R2). 모델 목록에 `word_timestamps` 속성을 두고 true인 모델만
  `verbose_json` + word 시각을 요청하며, 나머지는 `json`. 기본 `gpt-4o-mini-transcribe`, 예비 `whisper-1`.
- **Open**: 스파이크에서 `gpt-transcribe`·`gpt-4o-transcribe`에 word 시각을 요청해 보고, 되면 목록의 속성만 바꾼다.

## R2. 지표 계산을 음성 기반(VAD)으로

- **Decision**: 16kHz 모노 WAV를 30ms 프레임으로 나눠 RMS dBFS를 구하고, `max(하위 10% 프레임 dB + margin, floor)`
  를 넘는 프레임을 말소리로 본다. 150ms 미만 틈은 메운다(병합), 100ms 미만 말소리는 버린다. 결과 구간에서
  답변 길이(첫 시작~끝), 말한 시간 합, 구간 사이 침묵 목록을 만든다. numpy만 사용(기존 의존성).
- **Rationale**: 모든 받아쓰기 모델에서 같은 지표 → 모델을 바꿔도 등급 기준 불변(SC-002). whisper-1 종료에도 영향 없음.
- **Alternatives**: whisper-1 고정(종료 예정이라 기각), webrtcvad/silero(의존성 추가 대비 이득 작음 — 잡음 환경에서
  부족하면 재검토), 받아쓰기 두 번(비용 2배라 기각).
- **설정**: `timing_source`(`vad` 기본 | `words` — Azure 켰을 때 단어 시각을 쓰고 싶으면), `vad_frame_ms=30`,
  `vad_margin_db=12`, `vad_floor_dbfs=-50`, `vad_merge_gap_ms=150`, `vad_min_speech_ms=100`.

## R3. 필러 보존 힌트

- **Decision**: 받아쓰기 요청 `prompt`에 필러가 섞인 예시 문장(`stt_prompt` 설정)을 넣는다.
  기본값: `"Umm, let me think like, hmm... Okay, so, uh, I usually, um, go there."`
- **Rationale**: 프롬프트 문체를 따라가는 성질을 이용한 알려진 방법. 효과는 모델별로 스파이크에서 측정.

## R4. 평가 모델

- **Findings**: GPT-5 mini $0.25/$2, nano $0.05/$0.40 (100만 토큰, 제3자 자료에서 일관). GPT-5.x 이후 모델명·가격은
  자료끼리 상충해 확정 불가. GPT-5.1 이후는 추론 기본값이 다르다는 보고가 있다.
- **Decision**: 초기 후보 `gpt-5-nano`(빠름), `gpt-5-mini`(균형, 기본), `gpt-5`(고품질). 후보별 `reasoning_effort`
  (`minimal`/`low`)를 목록 파일에 두고 값이 있을 때만 요청에 넣는다. 새 모델은 목록 파일에 추가한다.

## R5. 사용 가능 모델 확인

- **Decision**: 서버가 `GET /v1/models`(`client.models.list()`)로 계정의 모델 id 집합을 받아 목록과 교집합을
  표시한다. 10분 캐시. 실패(키 없음·네트워크)면 `verified=false`로 모두 "확인 안 됨" 표시, 선택은 허용.
- **Rationale**: 계정·시점마다 쓸 수 있는 모델이 다르다. 코드 변경 없이 목록 파일만 관리.
- **보안**: 요청의 모델 이름은 목록 파일에 있는 것만 허용(임의 고가 모델 호출 방지, SC-006).

## R6. 다시 평가 (상태 없는 재사용)

- **Decision**: 데모 결과 이벤트에 `stt_raw`(받아쓰기 원본)를 함께 보낸다. 화면은 들고 있던 음성 + `stt_raw` +
  새 평가 모델로 같은 분석 요청을 다시 보낸다. 서버는 `stt_raw`가 있으면 받아쓰기를 건너뛴다.
- **Rationale**: 서버 저장 없음(001 FR-018 유지), 받아쓰기 비용·시간 절약.
- **검증**: `stt_raw`는 최대 900KB JSON, 엔진 값이 `azure` 또는 `openai:<목록에 있는 모델>`일 때만 받는다.

## R7. Azure 비활성화 방식

- **Decision**: `azure_enabled: bool = False`. 코드·의존성은 유지(opical PRD가 Azure 기준). 켜면 001의
  Azure → 예비 받아쓰기 흐름이 그대로 동작한다.
