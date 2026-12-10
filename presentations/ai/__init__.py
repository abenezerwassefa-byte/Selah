"""Structured presentation generation contracts and providers."""

from .contracts import AIResponseError, AIUnavailable, GenerationRequest, PresentationDraft, PresentationGenerator
from .service import generate_presentation_draft

__all__ = [
    'AIUnavailable',
    'AIResponseError',
    'GenerationRequest',
    'PresentationDraft',
    'PresentationGenerator',
    'generate_presentation_draft',
]
