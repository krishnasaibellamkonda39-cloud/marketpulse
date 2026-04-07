from fastapi import FastAPI
from dotenv import load_dotenv

load_dotenv()  # Must be first — loads GROQ_API_KEY before anything imports ai_service

from routes import ai, health  # noqa: E402

app = FastAPI(
    title="FastAPI × Groq Backend",
    version="2.0.0",
    description="AI-powered API using Groq (llama3-8b-8192)",
)

app.include_router(health.router)
app.include_router(ai.router, prefix="/ai", tags=["AI"])
