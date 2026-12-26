import json
import logging
from typing import Any, Dict, Optional

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class AIService:
    """
    Configurable LLM integration (Gemini API or OpenAI-compatible provider).
    All API keys stay strictly on the backend in environment variables.
    Always provides graceful fallback behavior when keys are missing or providers fail.
    """

    @property
    def is_configured(self) -> bool:
        provider = (settings.AI_PROVIDER or "mock").lower()
        if provider == "gemini":
            return bool(settings.GEMINI_API_KEY and "your-" not in settings.GEMINI_API_KEY.lower())
        if provider == "openai":
            return bool(settings.OPENAI_API_KEY and "your-" not in settings.OPENAI_API_KEY.lower())
        return False

    async def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 180,
        temperature: float = 0.4,
    ) -> Optional[str]:
        if not self.is_configured:
            return None

        provider = (settings.AI_PROVIDER or "mock").lower()
        try:
            async with httpx.AsyncClient(timeout=settings.AI_TIMEOUT_SECONDS) as client:
                if provider == "gemini":
                    url = (
                        f"https://generativelanguage.googleapis.com/v1beta/models/"
                        f"{settings.GEMINI_MODEL}:generateContent"
                    )
                    payload = {
                        "system_instruction": {"parts": [{"text": system_prompt}]},
                        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                        "generationConfig": {
                            "temperature": temperature,
                            "maxOutputTokens": max_tokens,
                        },
                    }
                    resp = await client.post(
                        url,
                        headers={"x-goog-api-key": settings.GEMINI_API_KEY},  # never in the URL
                        json=payload,
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    candidates = data.get("candidates") or []
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts") or []
                        text = "".join(p.get("text", "") for p in parts).strip()
                        return text or None
                elif provider == "openai":
                    url = f"{settings.OPENAI_BASE_URL.rstrip('/')}/chat/completions"
                    headers = {"Authorization": f"Bearer {settings.OPENAI_API_KEY}"}
                    payload = {
                        "model": settings.OPENAI_MODEL,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "max_tokens": max_tokens,
                        "temperature": temperature,
                    }
                    resp = await client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    choices = data.get("choices") or []
                    if choices:
                        text = (choices[0].get("message", {}).get("content") or "").strip()
                        return text or None
        except Exception as exc:
            logger.warning("AI provider (%s) call failed, using fallback: %s", provider, exc)
        return None


def build_fallback_commentary(ball_context: Dict[str, Any]) -> str:
    batter = ball_context.get("batter_name") or "The batter"
    bowler = ball_context.get("bowler_name") or "The bowler"
    runs = int(ball_context.get("runs") or 0)
    extras = int(ball_context.get("extras") or 0)
    extra_type = ball_context.get("extra_type")
    wickets = int(ball_context.get("wickets") or 0)
    wicket_kind = ball_context.get("wicket_kind") or "out"
    over_label = f"{max(0, int(ball_context.get('over_number', 1)) - 1)}.{ball_context.get('ball_number', 1)}"

    if wickets > 0:
        return f"WICKET! ({over_label}) {bowler} strikes as {batter} is dismissed ({wicket_kind})!"
    if extra_type == "wide":
        return f"({over_label}) Wide ball from {bowler}, {extras} extra run{'s' if extras != 1 else ''} added."
    if extra_type == "no_ball":
        if runs > 0:
            return f"({over_label}) No-ball from {bowler}! {batter} takes {runs} run{'s' if runs != 1 else ''} plus the extra."
        return f"({over_label}) No-ball! {bowler} oversteps, free hit incoming."
    if extra_type in ("bye", "leg_bye"):
        label = "leg bye" if extra_type == "leg_bye" else "bye"
        return f"({over_label}) {extras} {label}{'s' if extras != 1 else ''} sneaked past the keeper off {bowler}."
    if runs == 6:
        return f"SIX! ({over_label}) {batter} launches {bowler} cleanly over the boundary rope!"
    if runs == 4:
        return f"FOUR! ({over_label}) Crisp stroke by {batter} off {bowler}, races away to the fence."
    if runs == 3:
        return f"({over_label}) Great running! {batter} picks up three off {bowler}."
    if runs == 2:
        return f"({over_label}) Driven into the gap by {batter} off {bowler}, comfortable couple."
    if runs == 1:
        return f"({over_label}) {batter} works {bowler} away for a quick single to rotate strike."
    return f"({over_label}) Tight delivery from {bowler}, dot ball defended soundly by {batter}."


async def generate_ball_commentary(ball_context: Dict[str, Any]) -> tuple[str, str]:
    """
    Generates one concise line of cricket commentary grounded strictly in the provided ball facts.
    Returns (commentary_text, source) where source is 'ai' or 'fallback'.
    """
    fallback = build_fallback_commentary(ball_context)
    if not ai_service.is_configured:
        return fallback, "fallback"

    system_prompt = (
        "You are a concise, energetic live cricket commentator. Write EXACTLY ONE sentence "
        "(maximum 22 words) describing ONLY the delivery facts provided. "
        "Do NOT invent any career stats, records, crowd sizes, weather, or unprovided events."
    )
    user_prompt = f"Delivery facts (JSON): {json.dumps(ball_context)}"
    generated = await ai_service.generate_text(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        max_tokens=70,
        temperature=0.6,
    )
    if generated:
        clean = generated.replace("\n", " ").strip().strip('"')
        if clean:
            return clean[:280], "ai"
    return fallback, "fallback"


ai_service = AIService()
