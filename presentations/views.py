import base64
import re

from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, redirect, render
from django.conf import settings

from .models import Presentation
from .ai import AIResponseError, AIUnavailable, GenerationRequest, generate_presentation_draft


SAFE_FONTS = {'Manrope', 'Arial', 'Georgia', 'Verdana', 'Trebuchet MS'}
HEX_COLOR = re.compile(r'^#[0-9a-fA-F]{6}$')


@login_required(login_url='login')
def index(request):
    return render(request, 'editor.html')


def _split_content_into_slides(content):
    """Split manually edited content into readable two-line slides."""
    sections = re.split(r'\n\s*\n', content.strip())
    slides = []
    for section in sections:
        lines = [line.strip() for line in section.splitlines() if line.strip()]
        slides.extend('\n'.join(lines[index:index + 2]) for index in range(0, len(lines), 2))
    return slides


def generate_presentation(request):
    if not request.user.is_authenticated:
        return redirect('login')
    if request.method != 'POST':
        return render(request, 'editor.html', _editor_context())

    content = request.POST.get('content', '').strip()
    if not content:
        return render(request, 'editor.html', {
            **_editor_context(title=request.POST.get('title', '')),
            'error': 'Add some content before requesting a presentation.',
        })

    appearance, image_error = _appearance_from_post(request)
    if image_error:
        return render(request, 'editor.html', {
            **_editor_context(title=request.POST.get('title', ''), content=content, **appearance),
            'error': image_error,
        })

    try:
        draft = generate_presentation_draft(
            GenerationRequest(content=content),
            getattr(settings, 'SELAH_AI_PROVIDER', ''),
        )
    except (AIUnavailable, AIResponseError) as exc:
        return render(request, 'editor.html', {
            **_editor_context(title=request.POST.get('title', ''), content=content, **appearance),
            'error': f'{exc} Your content was not processed or saved.',
        })

    # Persist only validated provider output. No improvised fallback is used.
    presentation = Presentation.objects.create(
        owner=request.user,
        title=request.POST.get('title', '').strip()[:200] or draft.title or 'Untitled Presentation',
        content=content,
        slides=draft.to_storage(),
        **appearance,
    )
    return redirect('presentation_view', presentation_id=presentation.pk)


def _appearance_from_post(request, existing=None):
    try:
        font_size = max(24, min(72, int(request.POST.get('font_size', existing.font_size if existing else 42))))
    except (TypeError, ValueError):
        font_size = existing.font_size if existing else 42
    try:
        font_opacity = max(20, min(100, int(request.POST.get('font_opacity', existing.font_opacity if existing else 100))))
    except (TypeError, ValueError):
        font_opacity = existing.font_opacity if existing else 100

    font = request.POST.get('font', existing.font if existing else 'Manrope')
    if font not in SAFE_FONTS:
        font = 'Manrope'
    background = request.POST.get('background', existing.background if existing else '#171a18')
    text_color = request.POST.get('text_color', existing.text_color if existing else '#ffffff')
    if not HEX_COLOR.fullmatch(background):
        background = existing.background if existing else '#171a18'
    if not HEX_COLOR.fullmatch(text_color):
        text_color = existing.text_color if existing else '#ffffff'

    background_image = existing.background_image if existing else ''
    uploaded = request.FILES.get('background_image')
    if uploaded:
        allowed_types = {'image/jpeg', 'image/png', 'image/webp'}
        if uploaded.content_type not in allowed_types or uploaded.size > 5 * 1024 * 1024:
            return ({
                'font': font, 'font_size': font_size, 'font_opacity': font_opacity,
                'background': background, 'text_color': text_color, 'background_image': background_image,
            }, 'Choose a JPG, PNG, or WebP background image under 5 MB.')
        background_image = f"data:{uploaded.content_type};base64,{base64.b64encode(uploaded.read()).decode('ascii')}"

    return ({
        'font': font,
        'font_size': font_size,
        'font_opacity': font_opacity,
        'background': background,
        'text_color': text_color,
        'background_image': background_image,
    }, None)


def _editor_context(presentation=None, **values):
    defaults = {
        'title': presentation.title if presentation else '',
        'content': presentation.content if presentation else '',
        'font': presentation.font if presentation else 'Manrope',
        'font_size': presentation.font_size if presentation else 42,
        'font_opacity': presentation.font_opacity if presentation else 100,
        'background': presentation.background if presentation else '#171a18',
        'text_color': presentation.text_color if presentation else '#ffffff',
        'background_image': presentation.background_image if presentation else '',
    }
    defaults.update(values)
    return {'presentation': presentation, 'edit_mode': presentation is not None, **defaults}


@login_required(login_url='login')
def edit_presentation(request, presentation_id):
    presentation = get_object_or_404(Presentation, pk=presentation_id, owner=request.user)
    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        appearance, image_error = _appearance_from_post(request, existing=presentation)
        context = _editor_context(
            presentation,
            title=request.POST.get('title', ''),
            content=content,
            **appearance,
            error=image_error or ('Add some content to update your presentation.' if not content else ''),
        )
        if context['error']:
            return render(request, 'editor.html', context)

        presentation.title = request.POST.get('title', '').strip()[:200] or 'Untitled Presentation'
        presentation.content = content
        presentation.slides = _split_content_into_slides(content)
        for field, value in appearance.items():
            setattr(presentation, field, value)
        presentation.save()
        return redirect('presentation_view', presentation_id=presentation.pk)

    return render(request, 'editor.html', _editor_context(presentation))


@login_required(login_url='login')
def user_dashboard(request):
    return render(request, 'dashboard.html')


@login_required(login_url='login')
def previous_presentations(request):
    presentations = Presentation.objects.filter(owner=request.user).order_by('-created_at', '-pk')
    for item in presentations:
        saved_slides, _source_gaps = _unpack_saved_deck(item.slides)
        item.slide_count = len(saved_slides)
        if saved_slides and isinstance(saved_slides[0], dict):
            item.preview_text = saved_slides[0].get('main_message') or saved_slides[0].get('title', item.title)
        else:
            item.preview_text = saved_slides[0] if saved_slides else item.title
    return render(request, 'previous_presentations.html', {'presentations': presentations})


def _unpack_saved_deck(saved_value):
    """Read both current structured envelopes and legacy string-slide arrays."""
    if isinstance(saved_value, dict):
        slide_values = saved_value.get('slides', [])
        source_gaps = saved_value.get('source_gaps', [])
    else:
        slide_values = saved_value
        source_gaps = []
    if not isinstance(slide_values, list):
        slide_values = []
    if not isinstance(source_gaps, list):
        source_gaps = []
    return slide_values, source_gaps


def _viewer_slide(slide, index):
    """Normalize structured and historical slides for the Django template."""
    if isinstance(slide, str):
        return {'structured': False, 'text': slide, 'slide_number': index}
    if not isinstance(slide, dict):
        return {'structured': False, 'text': '', 'slide_number': index}
    return {
        'structured': True,
        'slide_number': slide.get('slide_number', index),
        'title': slide.get('title', ''),
        'main_message': slide.get('main_message', ''),
        'content_points': slide.get('content_points', []) if isinstance(slide.get('content_points', []), list) else [],
        'supporting_evidence': slide.get('supporting_evidence', []) if isinstance(slide.get('supporting_evidence', []), list) else [],
        'recommended_visual': slide.get('recommended_visual', ''),
        'suggested_layout': slide.get('suggested_layout', ''),
    }


@login_required(login_url='login')
def presentation_view(request, presentation_id):
    presentation = get_object_or_404(Presentation, pk=presentation_id, owner=request.user)
    saved_slides, source_gaps = _unpack_saved_deck(presentation.slides)
    viewer_slides = [_viewer_slide(slide, index) for index, slide in enumerate(saved_slides, start=1)]
    return render(request, 'viewer.html', {
        'presentation': presentation,
        'slides': viewer_slides,
        'source_gaps': source_gaps,
        'font': presentation.font,
        'font_size': presentation.font_size,
        'font_opacity': presentation.font_opacity / 100,
        'background': presentation.background,
        'text_color': presentation.text_color,
        'background_image': presentation.background_image,
    })


@login_required(login_url='login')
@require_POST
def delete_presentation(request, presentation_id):
    presentation = get_object_or_404(Presentation, pk=presentation_id, owner=request.user)
    presentation.delete()
    return redirect('previous_presentations')
