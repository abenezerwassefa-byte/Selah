# Selah

Selah is a Django presentation workspace for organizing source material and preparing clear, polished presentations for any audience.

## Product status

- Accounts include sign-up, sign-in, sign-out, and account settings.
- The workspace starts with a chat-style content composer. Users can attach multiple file types, see local previews, remove attachments, paste files, or drop them into the composer.
- Attachments currently stay in the browser session. They are not uploaded, stored, or processed by a model.
- The presentation editor provides a live slide preview and controls for colors, typeface, font size, opacity, and a background image.
- Saved presentations can be opened, edited, presented, and deleted by their owner.
- Presentation generation uses Qwen3 4B through the local Ollama HTTP API by default. It validates structured JSON before saving and does not substitute fabricated slides when Ollama fails.
- Generated slide content is stored in a versioned JSON envelope in the existing `slides` JSON field. The viewer supports this structured format and legacy saved slide strings; no migration is required for this change.

## Technology

- Python 3.13
- Django 6.1
- PostgreSQL through `dj-database-url` and Psycopg
- HTML, CSS, and JavaScript

Install dependencies from `requirements.txt`.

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
python -m pip install -r requirements.txt
```

### 3. Configure the local environment

Create a `.env` file beside `manage.py` with a development-only secret and PostgreSQL URL:

```dotenv
SECRET_KEY=replace-this-with-a-random-development-secret
DEBUG=True
DATABASE_URL=postgresql://selah_user:your_password@127.0.0.1:5432/selah
SELAH_OLLAMA_URL=http://127.0.0.1:11434
SELAH_OLLAMA_MODEL=qwen3:4b
SELAH_OLLAMA_TIMEOUT=180
```

Create the PostgreSQL database and user named in `DATABASE_URL` before continuing. `.env` is ignored by Git; do not commit secrets.

Install [Ollama](https://ollama.com/download), then download and start the local model:

```bash
ollama pull qwen3:4b
ollama serve
```

Keep Ollama running while Selah generates presentations. The adapter uses Python's standard library; no Ollama client package or paid API is required. If Ollama cannot be reached, the model is missing, or the response fails validation, Selah shows an error and does not save a generated presentation. For a Gunicorn deployment, allow enough request time for local inference (for example, `gunicorn --timeout 240 config.wsgi:application`).

### 4. Apply migrations and start Django

```bash
python manage.py migrate
python manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/), create an account, and open the workspace.

## Main pages

| Page | Path | Access |
| --- | --- | --- |
| Landing page | `/` | Public |
| Sign in | `/accounts/login/` | Public |
| Create account | `/accounts/signup/` | Public |
| Account settings | `/accounts/settings/` | Signed-in users |
| Workspace chat | `/user_dashboard/dashboard/` | Signed-in users |
| Content editor | `/user_dashboard/` | Signed-in users |
| Saved presentations | `/user_dashboard/previous-presentations/` | Signed-in users |
| View a saved presentation | `/user_dashboard/presentations/<id>/` | Owner only |

## Structured generation

Each new generated deck is saved with `schema_version`, `title`, `source_gaps`, and `slides`. Slides contain `slide_number`, `title`, `main_message`, `content_points`, `supporting_evidence`, `recommended_visual`, and `suggested_layout`. Source evidence must be copied from the supplied content; numeric claims in slide text are checked against that source. The viewer displays source notes, evidence, and creative visual/layout recommendations separately. Since saved decks use the existing JSON field, the structured format needs no database migration.

## Presentation viewer

Use Previous and Next or the arrow keys to move through slides. Select **Fullscreen** (or press `F`) to enter fullscreen; press `Escape` or use the fullscreen control to leave it.

## Production

For Render, use `pip install -r requirements.txt && python manage.py collectstatic --noinput` as the build command and `gunicorn config.wsgi:application` as the start command. Set a production `SECRET_KEY`, `DEBUG=False`, and a non-empty `ALLOWED_HOSTS`, and enforce HTTPS for sign-in and session cookies.
