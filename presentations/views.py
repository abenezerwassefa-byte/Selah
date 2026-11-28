import base64
import re

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .models import Presentation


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

    lyrics = request.POST.get('lyrics', '').strip()
    if not lyrics:
        return render(request, 'presentations.html', {'error': 'Add some lyrics to create your presentation.'})

    try:
        font_size = max(24, min(72, int(request.POST.get('font_size', 42))))
    except (TypeError, ValueError):
        font_size = 42
    try:
        font_opacity = max(20, min(100, int(request.POST.get('font_opacity', 100))))
    except (TypeError, ValueError):
        font_opacity = 100

    font = request.POST.get('font', 'Manrope')
    if font not in SAFE_FONTS:
        font = 'Manrope'
    background = request.POST.get('background', '#171a18')
    text_color = request.POST.get('text_color', '#ffffff')
    if not HEX_COLOR.fullmatch(background):
        background = '#171a18'
    if not HEX_COLOR.fullmatch(text_color):
        text_color = '#ffffff'

    background_image = ''
    uploaded = request.FILES.get('background_image')
    if uploaded:
        allowed_types = {'image/jpeg', 'image/png', 'image/webp'}
        if uploaded.content_type not in allowed_types or uploaded.size > 5 * 1024 * 1024:
            return render(request, 'presentations.html', {
                'error': 'Choose a JPG, PNG, or WebP background image under 5 MB.', 'lyrics': lyrics
            })
        background_image = f"data:{uploaded.content_type};base64,{base64.b64encode(uploaded.read()).decode('ascii')}"

    slides = _make_slides(lyrics)
    presentation = Presentation.objects.create(
        owner=request.user,
        title=request.POST.get('title', '').strip()[:200] or 'Untitled Presentation',
        lyrics=lyrics,
        slides=slides,
        font=font,
        font_size=font_size,
        font_opacity=font_opacity,
        background=background,
        text_color=text_color,
        background_image=background_image,
    )
    return redirect('presentation_view', presentation_id=presentation.pk)


@login_required(login_url='login')
def user_dashboard(request):
    presentations = Presentation.objects.filter(owner=request.user).order_by('-created_at', '-pk')
    return render(request, 'dashboard.html', {'presentations': presentations})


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
