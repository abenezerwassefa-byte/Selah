"""Provider-neutral seams for future presentation generation."""

from .contracts import AIUnavailable, GenerationRequest, PresentationDraft, PresentationGenerator
from .service import generate_presentation_draft

__all__ = [
    'AIUnavailable',
    'GenerationRequest',
    'PresentationDraft',
    'PresentationGenerator',
    'generate_presentation_draft',
]
