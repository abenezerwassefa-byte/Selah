from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render


def auth_page(request):
    return render(request, 'login.html')


def home(request):
    return render(request, 'home.html')


def signup_view(request):
    if request.method != 'POST':
        return render(request, 'signup.html')

    full_name = request.POST.get('full_name', '').strip()
    email = request.POST.get('email', '').strip().lower()
    password = request.POST.get('password', '')
    confirm_password = request.POST.get('confirm_password', '')
    context = {'full_name': full_name, 'email': email}

    if not full_name or not email or not password:
        context['error'] = 'Please complete every field.'
        return render(request, 'signup.html', context)
    if password != confirm_password:
        context['error'] = 'Those passwords do not match.'
        return render(request, 'signup.html', context)

    User = get_user_model()
    if User.objects.filter(email__iexact=email).exists():
        context['error'] = 'An account with that email already exists. Try signing in.'
        return render(request, 'signup.html', context)

    name_parts = full_name.split(maxsplit=1)
    user = User(username=email, email=email, first_name=name_parts[0],
                last_name=name_parts[1] if len(name_parts) > 1 else '')
    try:
        validate_password(password, user)
    except ValidationError as error:
        context['error'] = ' '.join(error.messages)
        return render(request, 'signup.html', context)

    user.set_password(password)
    user.save()
    login(request, user)
    return redirect('user_dashboard')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('user_dashboard')
    error = ''
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        user = authenticate(request, username=email, password=request.POST.get('password', ''))
        if user is not None:
            login(request, user)
            return redirect('user_dashboard')
        error = 'We could not sign you in with those details.'
    return render(request, 'login.html', {'error': error})


@login_required(login_url='login')
def logout_view(request):
    if request.method == 'POST':
        logout(request)
    return redirect('home')


@login_required(login_url='login')
def account_settings(request):
    user = request.user
    error = ''
    saved = False
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        current_password = request.POST.get('current_password', '')
        new_password = request.POST.get('new_password', '')
        if not full_name or not email:
            error = 'Name and email are required.'
        elif get_user_model().objects.filter(email__iexact=email).exclude(pk=user.pk).exists():
            error = 'That email address is already used by another account.'
        elif new_password and not user.check_password(current_password):
            error = 'Enter your current password to set a new one.'
        else:
            parts = full_name.split(maxsplit=1)
            user.first_name = parts[0]
            user.last_name = parts[1] if len(parts) > 1 else ''
            user.email = email
            user.username = email
            if new_password:
                try:
                    validate_password(new_password, user)
                except ValidationError as validation_error:
                    error = ' '.join(validation_error.messages)
            if not error:
                if new_password:
                    user.set_password(new_password)
                user.save()
                if new_password:
                    login(request, user)
                saved = True
    return render(request, 'account_settings.html', {'error': error, 'saved': saved})
