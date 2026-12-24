# Vaani

A browser demo where two people who speak different languages talk through their phones. One person holds a button and speaks; the other hears it translated and spoken aloud in their own language, and both see a transcript.

- Languages: Telugu (te-IN), Hindi (hi-IN), English (en-IN).
- Exactly two people per room. Only one person speaks at a time (push-to-talk turns).
- Backend: Python, FastAPI, Uvicorn with ONE worker (room, connection and turn state live in memory), SQLAlchemy 2 async with aiosqlite, pydantic-settings.
- AI: Sarvam AI through the `sarvamai` Python SDK. The API key stays on the server; the browser never sees it.
- Frontend: plain HTML, CSS and ES modules served by FastAPI as static files. No build step, no framework.
- Tests: pytest for the backend, `node --test` for browser logic that has no DOM dependency. Tests must never call the real Sarvam API.
- Never print, log or commit the contents of .env.

## Commits

- Use Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`, `chore:`, `refactor:` …) for the whole project.
- Split work into logical commits, one concern per commit.

## Dev server

- From step 1 on, keep `uvicorn app.main:app --reload --host 127.0.0.1 --port 8000` running in the background from the project venv. Don't stop it between steps; --reload picks up code changes. Restart it only if it crashes, after installing new requirements, or after changing .env.
- Before starting it, check whether port 8000 is already serving this app and reuse it if so.
- At the end of every step, check the server log for errors, and tell the user exactly what to open or try on http://localhost:8000 (the page) or http://localhost:8000/docs (the API) to see that step's change.
- Automated browser tests start their own server on a different port with a temporary database, and always stop it afterwards, so they never touch the dev server or vaani.db.

## Layout

```
app/main.py
app/core/       config, security, connections, turn_manager
app/db/         models, session
app/api/        schemas, events, rooms, websocket
app/services/   sarvam, speech_to_text, translator, text_to_speech, pipeline
app/static/     index.html, styles.css, app.js, api.js, microphone.js,
                pcm-worklet.js, resampler.js, push-to-talk.js
tests/
tests/js/
docs/
```
