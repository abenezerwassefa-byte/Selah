from django.utils.module_loading import import_string

from .contracts import AIUnavailable, GenerationRequest


def generate_presentation_draft(request: GenerationRequest, provider_path: str):
    """Load the configured provider or fail clearly; never invent a fallback draft."""
    if not provider_path:
        raise AIUnavailable('AI presentation generation is not available yet.')
    provider_type = import_string(provider_path)
    provider = provider_type()
    return provider.generate(request)
