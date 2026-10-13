import os
import json
import logging
from typing import Optional, Dict, Any
import httpx
from dotenv import load_dotenv

# Load env variables from backend/.env if present
load_dotenv()

logger = logging.getLogger(__name__)

GROQ_ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"


class LLMService:
    def __init__(self):
        self.api_key = os.getenv("LLM_API_KEY") or os.getenv("GROQ_API_KEY")
        self.provider = os.getenv("LLM_PROVIDER", "groq")
        self.model = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")

    def is_configured(self) -> bool:
        return bool(self.api_key and len(self.api_key) > 10)

    async def generate_json(self, system_prompt: str, user_prompt: str) -> Optional[Dict[str, Any]]:
        if not self.is_configured():
            logger.info("LLM not configured or missing API key.")
            return None

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
            "max_tokens": 1500,
        }

        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.post(GROQ_ENDPOINT, headers=headers, json=payload)
                if response.status_code != 200:
                    logger.warning(f"LLM API returned status {response.status_code}: {response.text}")
                    return None
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                return json.loads(content)
        except Exception as e:
            logger.warning(f"LLM call failed or timed out: {e}")
            return None


_default_llm: Optional[LLMService] = None

def get_llm_service() -> LLMService:
    global _default_llm
    if _default_llm is None:
        _default_llm = LLMService()
    return _default_llm
