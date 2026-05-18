"""
LLM Service - Unified interface for multiple LLM providers.
"""

import json
from typing import Optional
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config import settings


class LLMService:
    """Unified LLM interface supporting OpenAI, Anthropic, Groq, and OpenRouter."""

    def __init__(self):
        self.provider = settings.llm_provider
        self._client = None
        self._init_client()

    def _init_client(self):
        """Initialize the appropriate LLM client."""
        if self.provider == "openai":
            from openai import OpenAI
            self._client = OpenAI(api_key=settings.openai_api_key)
            self.model = settings.openai_model
        elif self.provider == "anthropic":
            from anthropic import Anthropic
            self._client = Anthropic(api_key=settings.anthropic_api_key)
            self.model = settings.anthropic_model
        elif self.provider == "groq":
            from openai import OpenAI
            self._client = OpenAI(api_key=settings.groq_api_key, base_url="https://api.groq.com/openai/v1")
            self.model = settings.groq_model
        elif self.provider == "openrouter":
            from openai import OpenAI
            self._client = OpenAI(api_key=settings.openrouter_api_key, base_url="https://openrouter.ai/api/v1")
            self.model = settings.openrouter_model
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")

        logger.info(f"LLM Service initialized with provider: {self.provider}, model: {self.model}")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=4, max=30))
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.8,
        max_tokens: int = 4096,
        response_format: Optional[dict] = None,
    ) -> str:
        """Generate text from the LLM."""
        try:
            if self.provider == "anthropic":
                return self._generate_anthropic(system_prompt, user_prompt, temperature, max_tokens)
            else:
                return self._generate_openai(system_prompt, user_prompt, temperature, max_tokens, response_format)
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            raise

    def _generate_openai(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
        response_format: Optional[dict] = None,
    ) -> str:
        kwargs = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_format:
            kwargs["response_format"] = response_format

        response = self._client.chat.completions.create(**kwargs)
        return response.choices[0].message.content

    def _generate_anthropic(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> str:
        response = self._client.messages.create(
            model=self.model,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.content[0].text

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
    ) -> dict:
        """Generate and parse JSON response."""
        if self.provider == "openai":
            response_format = {"type": "json_object"}
        else:
            response_format = None

        text = self.generate(system_prompt, user_prompt, temperature, response_format=response_format)

        # Clean and parse JSON
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]

        try:
            return json.loads(text.strip())
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON: {e}\nText: {text[:500]}")
            raise


llm = LLMService()
