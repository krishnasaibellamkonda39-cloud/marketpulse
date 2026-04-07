# FastAPI × Groq Backend

Migrated from `google-generativeai` → `groq` SDK.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# edit .env → set GROQ_API_KEY
```

## Run

```bash
uvicorn app.main:app --reload
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| POST | `/ai/summarize` | Summarise text |
| POST | `/ai/report` | Generate a structured report |
| POST | `/ai/generate` | Freeform prompt |

## Migration notes (Gemini → Groq)

| Before | After |
|--------|-------|
| `google-generativeai` | `groq` |
| `GOOGLE_API_KEY` | `GROQ_API_KEY` |
| `genai.configure(...)` | `Groq(api_key=...)` |
| `model.generate_content(prompt)` | `client.chat.completions.create(...)` |
| `response.text` | `response.choices[0].message.content` |

All AI calls are centralised in `app/services/ai_service.py`.  
Routes **never** import the Groq SDK directly.
