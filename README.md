# Selah

Selah is a Django web app for preparing and presenting worship lyrics. Signed-in users can create lyric presentations, choose their appearance, save them to their own account, and present them in a browser.

## What Selah currently does

- Lets users create an account, sign in, update account details, and change their password.
- Arranges lyrics into slides containing up to two lines each. Blank lines start a new stanza. This is deterministic Python logic; **no AI model is connected**.
- Lets users choose a presentation title, background color or image, text color, typeface, font size, and text opacity.
- Accepts JPG, PNG, and WebP background images up to 5 MB. The image is stored with the presentation in the database.
- Saves presentations to the signed-in user's account. Users can view, edit, and delete their own saved presentations from the dashboard.
- Provides a browser presentation viewer with previous/next buttons, keyboard navigation, and fullscreen mode.

## Current limitations

- Selah does not use AI to arrange or interpret lyrics.
- Selah does not listen to audio or automatically follow a song.
- There is no PowerPoint export or download feature. Presentations are viewed on the Selah website.
- The project does not currently include a production deployment configuration.

## Technology

- Python 3.13
- Django 6.1
- PostgreSQL through `dj-database-url` and Psycopg
- HTML, CSS, and JavaScript

The project currently has no `requirements.txt`; install the runtime dependencies with the command below.

## Run locally

### 1. Create and activate a virtual environment

On Windows PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install "Django==6.1.3" "dj-database-url==3.1.2" "psycopg[binary]==3.3.9" "python-dotenv==1.2.4"
```

### 3. Create a local environment file

Create a `.env` file in the project root (the same directory as `manage.py`) and set a development-only secret key and a PostgreSQL connection URL:

```dotenv
SECRET_KEY=replace-this-with-a-random-development-secret
DEBUG=True
DATABASE_URL=postgresql://selah_user:your_password@127.0.0.1:5432/selah
```

Create the PostgreSQL database and user named in `DATABASE_URL` before continuing. `.env` is ignored by Git; do not commit secrets.

### 4. Apply migrations and start Django

```bash
python manage.py migrate
python manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). Create an account from the sign-up page to use the dashboard and presentation editor.

## Main pages

| Page | Path | Access |
| --- | --- | --- |
| Landing page | `/` | Public |
| Sign in | `/accounts/login/` | Public |
| Create account | `/accounts/signup/` | Public |
| Account settings | `/accounts/settings/` | Signed-in users |
| Presentation builder | `/user_dashboard/` | Signed-in users |
| Dashboard and saved presentations | `/user_dashboard/dashboard/` | Signed-in users |
| View a saved presentation | `/user_dashboard/presentations/<id>/` | Owner only |

## Presentation controls

In the presentation viewer, use the Previous and Next buttons or the arrow keys to change slides. Select **Fullscreen** (or press `F`) to enter fullscreen; press `Escape` or use the fullscreen control to leave it.

## Tests and checks

Run Django's test discovery with:

```bash
python manage.py test
```

The current `accounts` and `presentations` test modules do not yet contain test cases.

## Production status

The current settings are intended for local development. Before deploying, configure a production `SECRET_KEY`, `DEBUG=False`, and a non-empty `ALLOWED_HOSTS`; configure `STATIC_ROOT` and a production static-file server; and enforce HTTPS for sign-in and session cookies. These settings are not yet wired for a hosting provider.
