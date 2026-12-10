import json
import re
from dataclasses import dataclass, field
from typing import Protocol


class AIUnavailable(RuntimeError):
    """Raised when the configured inference service cannot be reached."""


class AIResponseError(RuntimeError):
    """Raised when a provider response is malformed or fails validation."""


@dataclass(frozen=True)
class GenerationRequest:
    content: str
    presentation_type: str = 'auto'
    style: str = 'minimal'
    aspect_ratio: str = '16:9'


@dataclass(frozen=True)
class SourceGap:
    kind: str
    description: str
    source_evidence: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class PresentationDraft:
    title: str
    slides: list[dict]
    source_gaps: list[SourceGap] = field(default_factory=list)
    schema_version: str = '1.0'

    @classmethod
    def from_json(cls, raw: str, source_content: str) -> 'PresentationDraft':
        try:
            payload = json.loads(raw)
        except (json.JSONDecodeError, TypeError) as exc:
            raise AIResponseError('Ollama returned malformed JSON. Nothing was saved.') from exc

        if not isinstance(payload, dict):
            raise AIResponseError('The generated presentation must be a JSON object.')
        if set(payload) != {'title', 'slides', 'source_gaps'}:
            raise AIResponseError('The response must contain only title, slides, and source_gaps.')

        title = _required_text(payload, 'title', 200)
        raw_slides = payload.get('slides')
        if not isinstance(raw_slides, list) or not 1 <= len(raw_slides) <= 40:
            raise AIResponseError('The response must contain between 1 and 40 slides.')

        normalized_source = _normalize_whitespace(source_content).casefold()
        source_numbers = set(_FACT_NUMBER.findall(source_content))
        slides = []
        for index, raw_slide in enumerate(raw_slides, start=1):
            if not isinstance(raw_slide, dict):
                raise AIResponseError(f'Slide {index} must be a JSON object.')
            expected_slide_fields = {
                'slide_number', 'title', 'main_message', 'content_points',
                'supporting_evidence', 'recommended_visual', 'suggested_layout',
            }
            if set(raw_slide) != expected_slide_fields:
                raise AIResponseError(f'Slide {index} has missing or unexpected fields.')
            number = raw_slide.get('slide_number')
            if isinstance(number, bool) or not isinstance(number, int) or number != index:
                raise AIResponseError('Slide numbers must be sequential, starting at 1.')

            slide = {
                'slide_number': number,
                'title': _required_text(raw_slide, 'title', 160),
                'main_message': _required_text(raw_slide, 'main_message', 500),
                'content_points': _string_list(raw_slide, 'content_points', 8, 500),
                'supporting_evidence': _string_list(raw_slide, 'supporting_evidence', 8, 500, allow_empty=True),
                'recommended_visual': _required_text(raw_slide, 'recommended_visual', 500),
                'suggested_layout': _required_text(raw_slide, 'suggested_layout', 200),
            }

            for evidence in slide['supporting_evidence']:
                if _normalize_whitespace(evidence).casefold() not in normalized_source:
                    raise AIResponseError(
                        f'Slide {index} includes supporting evidence that is not present in the supplied content.'
                    )

            factual_text = ' '.join((slide['title'], slide['main_message'], *slide['content_points']))
            if set(_FACT_NUMBER.findall(factual_text)) - source_numbers:
                raise AIResponseError(
                    f'Slide {index} contains a number that was not supplied in the source. Nothing was saved.'
                )
            slides.append(slide)

        raw_gaps = payload.get('source_gaps')
        if not isinstance(raw_gaps, list) or len(raw_gaps) > 20:
            raise AIResponseError('The response must include a source_gaps list (it may be empty).')
        source_gaps = []
        for index, raw_gap in enumerate(raw_gaps, start=1):
            if (
                not isinstance(raw_gap, dict)
                or not isinstance(raw_gap.get('kind'), str)
                or raw_gap['kind'] not in {'missing', 'contradiction'}
            ):
                raise AIResponseError(f'Source note {index} must be marked missing or contradiction.')
            if set(raw_gap) != {'kind', 'description', 'source_evidence'}:
                raise AIResponseError(f'Source note {index} has missing or unexpected fields.')
            description = _required_text(raw_gap, 'description', 500)
            evidence = _string_list(raw_gap, 'source_evidence', 8, 500, allow_empty=True)
            if raw_gap['kind'] == 'contradiction' and len(evidence) < 2:
                raise AIResponseError(f'Contradiction note {index} must cite both conflicting source statements.')
            if raw_gap['kind'] == 'missing' and evidence:
                raise AIResponseError(f'Missing-information note {index} cannot cite evidence that was not supplied.')
            if any(_normalize_whitespace(item).casefold() not in normalized_source for item in evidence):
                raise AIResponseError(f'Source note {index} includes an excerpt not present in the supplied content.')
            if set(_FACT_NUMBER.findall(description)) - source_numbers:
                raise AIResponseError(f'Source note {index} contains a number not supplied in the source.')
            source_gaps.append(SourceGap(raw_gap['kind'], description, evidence))

        return cls(title=title, slides=slides, source_gaps=source_gaps)

    def to_storage(self) -> dict:
        """Use the existing JSONField for a versioned envelope; no DB migration needed."""
        return {
            'schema_version': self.schema_version,
            'title': self.title,
            'source_gaps': [
                {'kind': gap.kind, 'description': gap.description, 'source_evidence': gap.source_evidence}
                for gap in self.source_gaps
            ],
            'slides': self.slides,
        }


class PresentationGenerator(Protocol):
    """Interface implemented by locally or remotely hosted inference adapters."""

    def generate(self, request: GenerationRequest) -> PresentationDraft:
        """Return a validated editable draft grounded in supplied source content."""
        ...


def _required_text(payload: dict, field_name: str, max_length: int) -> str:
    value = payload.get(field_name)
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > max_length:
        raise AIResponseError(f'The response has a missing or invalid {field_name} field.')
    return value.strip()


def _string_list(payload: dict, field_name: str, max_items: int, max_length: int, allow_empty=False) -> list[str]:
    values = payload.get(field_name)
    if not isinstance(values, list) or len(values) > max_items or (not allow_empty and not values):
        raise AIResponseError(f'The response has a missing or invalid {field_name} list.')
    if any(not isinstance(value, str) or not value.strip() or len(value.strip()) > max_length for value in values):
        raise AIResponseError(f'The response contains an invalid item in {field_name}.')
    return [value.strip() for value in values]


def _normalize_whitespace(value: str) -> str:
    return ' '.join(value.split())


# Numeric claims are particularly easy to invent. They must be present in source
# text; slide numbering and visual/layout recommendations are intentionally excluded.
_FACT_NUMBER = re.compile(r'(?<!\w)(?:[$€£]\s*)?-?\d[\d,]*(?:\.\d+)?\s*%?(?!\w)')


def presentation_json_schema() -> dict:
    slide = {
        'type': 'object',
        'additionalProperties': False,
        'required': [
            'slide_number', 'title', 'main_message', 'content_points',
            'supporting_evidence', 'recommended_visual', 'suggested_layout',
        ],
        'properties': {
            'slide_number': {'type': 'integer', 'minimum': 1},
            'title': {'type': 'string'},
            'main_message': {'type': 'string'},
            'content_points': {'type': 'array', 'items': {'type': 'string'}},
            'supporting_evidence': {'type': 'array', 'items': {'type': 'string'}},
            'recommended_visual': {'type': 'string'},
            'suggested_layout': {'type': 'string'},
        },
    }
    source_gap = {
        'type': 'object',
        'additionalProperties': False,
        'required': ['kind', 'description', 'source_evidence'],
        'properties': {
            'kind': {'type': 'string', 'enum': ['missing', 'contradiction']},
            'description': {'type': 'string'},
            'source_evidence': {'type': 'array', 'items': {'type': 'string'}},
        },
    }
    return {
        'type': 'object',
        'additionalProperties': False,
        'required': ['title', 'slides', 'source_gaps'],
        'properties': {
            'title': {'type': 'string'},
            'slides': {'type': 'array', 'minItems': 1, 'maxItems': 40, 'items': slide},
            'source_gaps': {'type': 'array', 'items': source_gap},
        },
    }
