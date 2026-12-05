from __future__ import annotations

import logging
import re
from typing import Literal

from pydantic import BaseModel, Field, ValidationError, model_validator

from core.config import settings

logger = logging.getLogger(__name__)
_GOOGLE_API_KEY_RE = re.compile(r'\bAIza[0-9A-Za-z_-]{20,}\b')
_SENSITIVE_VALUE_RE = re.compile(
    r"""(?ix)
    (["']?(?:api[_-]?key|x-goog-api-key|key|authorization|token|password|secret)
    ["']?\s*[:=]\s*)
    (?:Bearer\s+)?(?:"[^"]*"|'[^']*'|[^\s,;&}]+)
    """
)


class ProduceBoundingBox(BaseModel):
    x_min: int = Field(ge=0, le=1000)
    y_min: int = Field(ge=0, le=1000)
    x_max: int = Field(ge=0, le=1000)
    y_max: int = Field(ge=0, le=1000)

    @model_validator(mode='after')
    def validate_bounds(self) -> ProduceBoundingBox:
        if self.x_max <= self.x_min or self.y_max <= self.y_min:
            raise ValueError('Bounding box must have positive width and height')
        return self


class LiveProduceAnalysis(BaseModel):
    produce_type: str = Field(min_length=1, max_length=80)
    freshness: Literal['Fresh', 'Rotten', 'Partially Rotten', 'Uncertain']
    quality_score: int = Field(ge=0, le=100)
    inspection_decision: Literal['Accept', 'Review', 'Reject']
    confidence: float = Field(ge=0, le=100)
    explanation: str = Field(min_length=1, max_length=500)
    visible_defects: list[str] = Field(max_length=20)
    bounding_box: ProduceBoundingBox | None

    @model_validator(mode='after')
    def normalize_uncertain_analysis(self) -> LiveProduceAnalysis:
        self.produce_type = self.produce_type.strip()
        self.explanation = self.explanation.strip()
        if not self.produce_type or self.produce_type.casefold() in {'unknown', 'uncertain', 'not visible'}:
            self.produce_type = 'Unknown'
            self.freshness = 'Uncertain'
            self.quality_score = 50
            self.inspection_decision = 'Review'
            self.confidence = min(self.confidence, 50)
            self.bounding_box = None
            self.visible_defects = []
            self.explanation = 'No produce type can be identified reliably from the visible frame.'
        elif self.freshness == 'Uncertain':
            self.quality_score = 50
            self.inspection_decision = 'Review'
            self.confidence = min(self.confidence, 50)
        if not self.explanation:
            raise ValueError('An evidence-based explanation is required')
        return self


class GeminiAnalysisError(Exception):
    pass


_PROMPT = """Inspect all clearly visible produce in this single live camera frame.
Return only the requested structured JSON. Identify its produce type; classify
visible external freshness as Fresh, Rotten, Partially Rotten, or Uncertain; assign
a visible-condition quality score from 0 to 100; list visible defects such as
bruises, mold, cuts, discoloration, shriveling, or decay; choose Accept, Review,
or Reject; and explain the decision using only visible evidence.

Do not use produce identity alone to determine freshness. Do not claim internal rot
can be detected from an external camera image. If the produce or its condition is
obscured, blurry, or otherwise cannot be assessed reliably, classify it Uncertain,
use quality_score 50 as a neutral placeholder (not a measured grade), and choose
Review. If no produce type can be identified, use produce_type "Unknown", list no
defects, and return no bounding box. Choose Accept only for visibly Fresh produce,
Reject for clearly Rotten produce with visible evidence, and Review for all
ambiguous or Partially Rotten cases.

Confidence is an approximate estimate of how reliably the visible produce and its
condition can be assessed, not a calibrated probability. List only defects visible
in the frame. Return an approximate produce bounding box as integer coordinates
normalized from 0 to 1000: x_min, y_min, x_max, y_max, with (0, 0) at the top-left.
Return null if its location cannot be estimated reliably."""


def _safe_diagnostic_value(value: object) -> int | str | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_.-]{1,64}', value):
        return value
    return None


def _safe_error_message(exc: Exception) -> str:
    message = _GOOGLE_API_KEY_RE.sub('<redacted API key>', str(exc))
    message = _SENSITIVE_VALUE_RE.sub(r'\1<redacted>', message)
    return message[:1200]


def _failure_message(exc: Exception) -> str:
    status_code = getattr(exc, 'status_code', None)
    if not isinstance(status_code, int):
        status_code = getattr(exc, 'code', None)
    status = getattr(exc, 'status', None)
    if (
        status_code == 401
        or status_code == 403
        or status == 'UNAUTHENTICATED'
        or status == 'PERMISSION_DENIED'
    ):
        return "Gemini rejected this server's credentials or permissions. Check GEMINI_API_KEY and API access."
    if status_code == 404 or status == 'NOT_FOUND':
        return 'The configured Gemini model was not found. Verify GEMINI_MODEL on the backend.'
    if status_code == 429 or status == 'RESOURCE_EXHAUSTED':
        return 'Gemini quota or rate limit reached. Check the Google AI project quota.'
    if status_code == 400 or status == 'INVALID_ARGUMENT':
        return 'Gemini rejected the analysis request. Check the backend Gemini model configuration and logs.'
    return 'Live camera analysis is temporarily unavailable. Try again shortly.'


def _generate_response(image_bytes: bytes):
    from google import genai
    from google.genai import types

    with genai.Client(api_key=settings.gemini_api_key) as client:
        return client.models.generate_content(
            model=settings.gemini_model,
            contents=[
                _PROMPT,
                types.Part.from_bytes(data=image_bytes, mime_type='image/jpeg'),
            ],
            config=types.GenerateContentConfig(
                response_mime_type='application/json',
                response_schema=LiveProduceAnalysis,
                temperature=0,
            ),
        )


def analyze_live_frame(image_bytes: bytes) -> LiveProduceAnalysis:
    if not settings.gemini_api_key.strip():
        raise GeminiAnalysisError('Live camera analysis is not configured on this server.')
    if not settings.gemini_model.strip():
        raise GeminiAnalysisError('Live camera analysis has no configured Gemini model.')

    try:
        response = _generate_response(image_bytes)
    except Exception as exc:
        logger.warning(
            'Gemini frame analysis failed: exception_class=%s code=%s status=%s message=%s',
            type(exc).__name__,
            _safe_diagnostic_value(getattr(exc, 'code', None)),
            _safe_diagnostic_value(getattr(exc, 'status', None)),
            _safe_error_message(exc),
        )
        raise GeminiAnalysisError(_failure_message(exc)) from None

    if not response.text:
        raise GeminiAnalysisError('Gemini returned an empty analysis. Try scanning the frame again.')
    try:
        return LiveProduceAnalysis.model_validate_json(response.text)
    except ValidationError:
        logger.warning('Gemini returned a frame analysis that failed schema validation')
        raise GeminiAnalysisError('Gemini returned an invalid analysis. Try scanning the frame again.') from None
