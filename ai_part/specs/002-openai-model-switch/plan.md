# Implementation Plan: Azure 비활성화 + 데모 모델 전환

**Branch**: `002-openai-model-switch` | **Date**: 2026-11-09 | **Spec**: [spec.md](./spec.md)

## Summary

Azure를 설정으로 끄고(기본 꺼짐) OpenAI만으로 분석한다. 지표의 시간 관련 값은 음성 파일의 말소리 구간(VAD)에서,
단어·필러는 받아쓴 텍스트에서 계산해 받아쓰기 모델과 무관하게 만든다. 모델 후보는 `core/models.yaml`로 관리하고
OpenAI `/v1/models`로 사용 가능 여부를 확인해 데모 화면 버튼으로 고르게 한다. 받아쓰기 원본을 화면에 돌려줘
"다른 평가 모델로 다시 평가"를 서버 저장 없이 지원한다.

## Technical Context

**Language/Version**: Python 3.12, 바닐라 JS (001과 동일)

**Primary Dependencies**: 001과 동일 (openai, numpy, pyyaml, fastapi). 추가 의존성 없음

**Storage**: N/A (모델 목록 조회 결과만 메모리 10분 캐시)

**Testing**: pytest — VAD는 합성 음성(사인파+무음)으로, OpenAI는 가짜 클라이언트로

**Target Platform / Project Type / Scale**: 001과 동일

**Performance Goals**: 1분 답변 30초 이내(기본 모델), 다시 평가는 처음 분석보다 빠름

**Constraints**: 계약 변경 없음, 목록 밖 모델 거부, 결과 저장 없음, `stt_raw` 최대 900KB

## Constitution Check (v1.2.0)

| 원칙 | 반영 | 결과 |
|---|---|---|
| I. 결정적 등급 | 등급 입력은 VAD 시간 지표 + 텍스트 지표. 같은 음성·같은 받아쓰기면 같은 등급 | ✅ |
| II. 문법 제외 | 변경 없음 | ✅ |
| III. STT 원본 재사용 | `stt_raw`(azure/openai)로 일반화, 재평가·`--from-raw`에서 받아쓰기 생략 | ✅ |
| IV. 데이터 계약 | `ai_schemas.py` 무변경. `stt_provider`에 `openai:<모델>` 기록 | ✅ |
| V. 설정 기반 순수 지표 | VAD 기준값·필러 힌트·모델 목록 모두 설정/YAML. VAD·timing 순수 함수 + 테스트 | ✅ |
| VI. 이식 가능한 구조 | 코어(`worker/`, `core/`) 변경, 모델 가용성 조회·버튼은 `demo/` | ✅ |
| VII. 비밀 키 격리 | 모델 목록 응답·결과 이벤트에 키 없음. `stt_raw`는 받아쓰기 응답뿐 | ✅ |

## Project Structure

```text
core/
├── config.py            # + azure_enabled, openai_stt_fallback_model, stt_prompt, timing_source, vad_*
├── models.yaml          # 모델 후보 목록 (신규)
└── model_catalog.py     # 목록 로딩·검증 (신규, 순수)

worker/
├── analysis.py          # Azure 분기, stt_model/llm_model, stt_raw 재사용, VAD 타이밍, timings
├── audio.py             # + load_pcm() (numpy 배열)
├── stt/
│   ├── azure.py         # 그대로 (azure_enabled일 때만)
│   ├── openai_stt.py    # 신규: 모델별 응답 형식, prompt, raw 보존/파싱 (whisper.py 대체)
│   └── raw.py           # 신규: SttRaw 직렬화·파싱 (azure/openai)
├── metrics/
│   ├── vad.py           # 신규: speech_segments(samples, rate, ...)
│   ├── timing.py        # 신규: SpeechTiming, from_segments(), from_words()
│   ├── text.py          # 신규: tokenize()
│   └── summary.py       # tokens + timing 기반으로 변경
└── llm/evaluate.py      # model, reasoning_effort 인자

demo/
├── models.py            # 신규: 가용성 조회(10분 캐시) + 화면용 목록
├── router.py            # /demo/api/models, analyze 모델·stt_raw 필드
└── static/              # 모델 버튼 그룹, 결과의 모델·시간, 다시 평가

scripts/model_spike.py   # 신규: 계정 모델 확인 + 받아쓰기 모델 비교
```

삭제: `worker/stt/whisper.py`, `worker/metrics/pause.py`(timing.py로 대체).

## Risks

| 위험 | 대응 |
|---|---|
| 에너지 VAD가 잡음에 약함 | 기준값 설정화, 준비 녹음으로 보정. 부족하면 webrtcvad 검토 |
| 받아쓰기 모델이 필러 삭제 | 필러 힌트 prompt, 스파이크에서 모델별 측정 |
| 발음 기준 제외로 등급 분포 변화 | 준비 녹음으로 yaml 재보정 (SC-004) |
| 모델 id 변동 | 목록 파일 + `/v1/models` 교집합 |
