from dataclasses import dataclass, field
from typing import Protocol


class AIUnavailable(RuntimeError):
    """Raised when no presentation generation provider is configured."""


@dataclass(frozen=True)
class GenerationRequest:
    content: str
    presentation_type: str = 'auto'
    style: str = 'minimal'
    aspect_ratio: str = '16:9'


@dataclass
class PresentationDraft:
    title: str
    slides: list[str] = field(default_factory=list)


class PresentationGenerator(Protocol):
    """Interface implemented later by local or hosted inference adapters."""

    def generate(self, request: GenerationRequest) -> PresentationDraft:
        """Return an editable draft grounded in the supplied source content."""
        ...
