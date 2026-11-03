"""docs/SCHEMA.md §2 Enum 정의와 1:1. 값을 추가하면 SCHEMA.md도 같은 PR에서 수정한다."""

from enum import StrEnum


class Grade(StrEnum):
    NL = "NL"
    NM = "NM"
    NH = "NH"
    IL = "IL"
    IM1 = "IM1"
    IM2 = "IM2"
    IM3 = "IM3"
    IH = "IH"
    AL = "AL"

    @property
    def rank(self) -> int:
        return list(Grade).index(self)


class ConsentType(StrEnum):
    TERMS = "terms"
    PRIVACY = "privacy"
    AZURE_TRANSFER = "azure_transfer"
    OPENAI_TRANSFER = "openai_transfer"
    RESEARCH = "research"


class TopicCategory(StrEnum):
    OCCUPATION = "occupation"
    RESIDENCE = "residence"
    LEISURE = "leisure"
    HOBBY = "hobby"
    SPORT = "sport"
    TRAVEL = "travel"
    UNEXPECTED = "unexpected"


class QuestionType(StrEnum):
    SELF_INTRO = "self_intro"
    DESCRIPTION = "description"
    ROUTINE = "routine"
    PAST_EXPERIENCE = "past_experience"
    ROLEPLAY_ASK = "roleplay_ask"
    ROLEPLAY_SOLVE = "roleplay_solve"
    COMPARISON = "comparison"
    ISSUE = "issue"


class ExamSection(StrEnum):
    SELF_INTRO = "self_intro"
    COMBO = "combo"
    UNEXPECTED = "unexpected"
    ROLEPLAY = "roleplay"
    COMPARISON_ISSUE = "comparison_issue"


class SessionMode(StrEnum):
    MOCK = "mock"
    PRACTICE = "practice"


class SessionStatus(StrEnum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class UploadStatus(StrEnum):
    PENDING = "pending"
    UPLOADED = "uploaded"
    FAILED = "failed"


class JobStatus(StrEnum):
    """절대 규칙 8: 분석 상태 값은 이 6개만 쓴다 (프론트·API·DB 공통)."""

    PENDING_UPLOAD = "pending_upload"
    QUEUED = "queued"
    PROCESSING = "processing"
    SUCCEEDED = "succeeded"
    PARTIAL = "partial"
    FAILED = "failed"

    @property
    def is_terminal(self) -> bool:
        return self in (JobStatus.SUCCEEDED, JobStatus.PARTIAL, JobStatus.FAILED)


class SttEngine(StrEnum):
    AZURE = "azure"
    WHISPER = "whisper"


class Predictor(StrEnum):
    RULE_V1 = "rule_v1"
    MODEL_V1 = "model_v1"


class RetryReason(StrEnum):
    """모의고사 기술 실패 재녹음 사유 (PRD D8)."""

    TOO_SHORT = "too_short"
    SILENT = "silent"
    MIC_ERROR = "mic_error"


class StudyRole(StrEnum):
    OWNER = "owner"
    MEMBER = "member"


class PostType(StrEnum):
    AUTO_CERT = "auto_cert"
    SHARE = "share"
