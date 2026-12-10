from django.utils.module_loading import import_string

from .contracts import AIResponseError, AIUnavailable, GenerationRequest


def generate_presentation_draft(request: GenerationRequest, provider_path: str):
    """Load the configured provider or fail clearly; never invent a fallback draft."""
    if not provider_path:
        raise AIUnavailable('No presentation provider is configured. Nothing was saved.')
    try:
        provider_type = import_string(provider_path)
        provider = provider_type()
        return provider.generate(request)
    except (AIUnavailable, AIResponseError):
        raise
    except Exception as exc:
        raise AIUnavailable('Presentation generation failed. Check the local Ollama service and try again.') from exc
