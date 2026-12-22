import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder
from .api.v1 import v1_router
from .schemas.common import APIError, ErrorCode

app = FastAPI(
    title="Wayfarer API",
    description="API for the Wayfarer multi-agent travel planning assistant.",
    version="0.1.0",
)

# backend/.env is loaded when the v1 router imports the LLM service, before this runs
DEFAULT_CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
cors_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()] or DEFAULT_CORS_ORIGINS

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content=APIError(
            code=ErrorCode.VALIDATION_ERROR,
            message="Request validation failed",
            details=jsonable_encoder(exc.errors())
        ).model_dump()
    )

app.include_router(v1_router)


@app.get("/health", tags=["health"])
async def health():
    return {
        "status": "healthy",
        "service": "wayfarer-api",
        "version": "0.1.0",
        "mode": "scaffold",
        "provider_integrations": "not_configured",
    }


@app.get("/health/readiness", tags=["health"])
async def readiness():
    from .services.llm import get_llm_service
    from .services.provider_cache import provider_cache_stats
    from .adapters.flights.duffel import DuffelFlightAdapter
    from .adapters.hotels.hotelbeds import HotelbedsHotelAdapter
    from .adapters.activities.opentripmap import OpenTripMapAdapter
    from .adapters.serpapi import SerpApiSearch

    llm = get_llm_service()
    providers = {
        "flights_serpapi": SerpApiSearch().is_configured(),
        "hotels_serpapi": SerpApiSearch().is_configured(),
        "flights_duffel": DuffelFlightAdapter().is_configured(),
        "hotels_hotelbeds": HotelbedsHotelAdapter().is_configured(),
        "activities_opentripmap": OpenTripMapAdapter().is_configured(),
    }

    return {
        "status": "ready",
        "service": "wayfarer-api",
        "version": "0.1.0",
        "database": "connected",
        "llm_provider": llm.provider,
        "llm_configured": llm.is_configured(),
        "providers_configured": providers,
        "provider_cache": provider_cache_stats(),
        "mode": "live_enabled" if (llm.is_configured() or any(providers.values())) else "demo_ready",
    }



