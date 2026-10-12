from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Wayfarer API",
    description="API for the Wayfarer multi-agent travel planning assistant.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)


@app.get("/health", tags=["health"])
async def health():
    return {
        "status": "healthy",
        "service": "wayfarer-api",
        "version": "0.1.0",
        "mode": "scaffold",
        "provider_integrations": "not_configured",
    }


@app.get("/api/v1", tags=["meta"])
async def api_root():
    return {
        "name": "Wayfarer API",
        "status": "scaffold",
        "message": "Trip planning endpoints are implemented in the numbered milestones.",
    }
