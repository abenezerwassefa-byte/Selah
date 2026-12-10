import base64
import re

from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, redirect, render
from django.conf import settings

from .models import Presentation
from .ai import AIUnavailable, GenerationRequest, generate_presentation_draft


SAFE_FONTS = {'Manrope', 'Arial', 'Georgia', 'Verdana', 'Trebuchet MS'}
HEX_COLOR = re.compile(r'^#[0-9a-fA-F]{6}$')


@login_required(login_url='login')
def index(request):
    return render(request, 'presentations.html')


def _make_slides(lyrics):
    """Keep stanza breaks intact and arrange each stanza as two-line slides."""
    stanzas = re.split(r'\n\s*\n', lyrics.strip())
    slides = []
    for stanza in stanzas:
        lines = [line.strip() for line in stanza.splitlines() if line.strip()]
        slides.extend('\n'.join(lines[index:index + 2]) for index in range(0, len(lines), 2))
    return slides


def generate_presentation(request):
    if not request.user.is_authenticated:
        return redirect('login')
    if request.method != 'POST':
        return render(request, 'presentations.html')

    content = request.POST.get('content', request.POST.get('lyrics', '')).strip()
    if not content:
        return render(request, 'presentations.html', {
            **_editor_context(title=request.POST.get('title', '')),
            'error': 'Add some content before requesting a presentation.',
        })

    appearance, image_error = _appearance_from_post(request)
    if image_error:
        return render(request, 'presentations.html', {
            **_editor_context(title=request.POST.get('title', ''), lyrics=content, **appearance),
            'error': image_error,
        })

    try:
        draft = generate_presentation_draft(
            GenerationRequest(content=content),
            getattr(settings, 'SELAH_AI_PROVIDER', ''),
        )
    except AIUnavailable as exc:
        return render(request, 'presentations.html', {
            **_editor_context(title=request.POST.get('title', ''), lyrics=content, **appearance),
            'error': f'{exc} Your content was not processed or saved.',
        })

    # Persist only provider-produced output. No local chunking fallback is used.
    presentation = Presentation.objects.create(
        owner=request.user,
        title=request.POST.get('title', '').strip()[:200] or draft.title or 'Untitled Presentation',
        lyrics=content,
        slides=draft.slides,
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
        'lyrics': presentation.lyrics if presentation else '',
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
        lyrics = request.POST.get('lyrics', '').strip()
        appearance, image_error = _appearance_from_post(request, existing=presentation)
        context = _editor_context(
            presentation,
            title=request.POST.get('title', ''),
            lyrics=lyrics,
            **appearance,
            error=image_error or ('Add some lyrics to update your presentation.' if not lyrics else ''),
        )
        if context['error']:
            return render(request, 'presentations.html', context)

        presentation.title = request.POST.get('title', '').strip()[:200] or 'Untitled Presentation'
        presentation.lyrics = lyrics
        presentation.slides = _make_slides(lyrics)
        for field, value in appearance.items():
            setattr(presentation, field, value)
        presentation.save()
        return redirect('presentation_view', presentation_id=presentation.pk)

    return render(request, 'presentations.html', _editor_context(presentation))


@login_required(login_url='login')
def user_dashboard(request):
    return render(request, 'dashboard.html')


@login_required(login_url='login')
def previous_presentations(request):
    presentations = Presentation.objects.filter(owner=request.user).order_by('-created_at', '-pk')
    return render(request, 'previous_presentations.html', {'presentations': presentations})


@login_required(login_url='login')
def viewer(request):
    return render(request, 'presentations.html')


@login_required(login_url='login')
def presentation_view(request, presentation_id):
    presentation = get_object_or_404(Presentation, pk=presentation_id, owner=request.user)
    return render(request, 'viewer.html', {
        'presentation': presentation,
        'slides': presentation.slides,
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
