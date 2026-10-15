from hashlib import sha256
import json
import os


PROVIDER_TTLS = {
    "duffel": ("FLIGHT_CACHE_TTL_SECONDS", 900),
    "hotelbeds": ("HOTEL_CACHE_TTL_SECONDS", 3600),
    "opentripmap": ("ACTIVITY_CACHE_TTL_SECONDS", 86400),
}


def provider_ttl(provider: str) -> int:
    variable, default = PROVIDER_TTLS[provider]
    try:
        return max(0, int(os.getenv(variable, str(default))))
    except ValueError:
        return default


def request_hash(**parameters) -> str:
    def normalize(value):
        if isinstance(value, str):
            return " ".join(value.split()).casefold()
        if isinstance(value, list):
            return [normalize(item) for item in value]
        return value

    canonical = {name: normalize(value) for name, value in parameters.items()}
    return sha256(json.dumps(canonical, default=str, sort_keys=True).encode("utf-8")).hexdigest()
