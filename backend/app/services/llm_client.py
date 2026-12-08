import json
import logging
import re
import time
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class LLMNotConfiguredError(RuntimeError):
    """Raised when an AI operation is requested without a configured LLM API key."""


class LLMRequestError(RuntimeError):
    """Raised when the configured LLM provider returns an error or invalid payload."""


def _extract_json_block(raw: str) -> Any:
    # Remove optional <think>...</think> reasoning tags produced by reasoning models (e.g. Qwen)
    text = re.sub(r"<think>[\s\S]*?</think>", "", raw, flags=re.I).strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        for start_ch, end_ch in [("{", "}"), ("[", "]")]:
            s_idx = text.find(start_ch)
            e_idx = text.rfind(end_ch)
            if s_idx != -1 and e_idx != -1 and e_idx > s_idx:
                try:
                    return json.loads(text[s_idx : e_idx + 1])
                except json.JSONDecodeError:
                    pass
        raise


def _parse_rate_limit_wait(detail: str, retry_after_hdr: Optional[str], attempt: int) -> float:
    if retry_after_hdr:
        try:
            return max(1.0, min(65.0, float(retry_after_hdr)))
        except ValueError:
            pass
    m = re.search(r"try again in\s+([\d.]+)\s*(ms|s|m)?", detail, re.I)
    if m:
        val = float(m.group(1))
        unit = (m.group(2) or "s").lower()
        if unit == "ms":
            val = val / 1000.0
        elif unit == "m":
            val = val * 60.0
        return max(1.5, min(65.0, val + 1.0))
    return min(60.0, 4.0 * (attempt + 1))


def _parse_otpm_limit(detail: str) -> Optional[int]:
    m = re.search(r"Limit\s+(\d+)\s*,\s*Requested\s+(\d+)", detail, re.I)
    if m:
        return int(m.group(1))
    return None


class LLMClient:
    """Provider-agnostic OpenAI-compatible LLM client with OTPM/TPM rate-limit pacing."""

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()

    @property
    def is_configured(self) -> bool:
        return self.settings.llm_configured

    def ensure_configured(self) -> None:
        if not self.is_configured:
            raise LLMNotConfiguredError(
                f"LLM provider '{self.settings.LLM_PROVIDER}' is not configured. "
                "Please set LLM_API_KEY in backend/.env and restart the backend."
            )

    def _model_candidates(self, fast_tier: bool = False) -> List[str]:
        """
        Returns configured primary model + optional secondary model (`LLM_SECONDARY_MODEL`).
        Never hardcodes unverified external model IDs that may return HTTP 404 on a user's org.
        """
        primary = (self.settings.LLM_MODEL or "").strip()
        secondary = (self.settings.LLM_SECONDARY_MODEL or "").strip()
        candidates: List[str] = []
        order = [secondary, primary] if (fast_tier and secondary) else [primary, secondary]
        for m in order:
            if m and m not in candidates:
                candidates.append(m)
        return candidates or [primary or "gpt-4o-mini"]

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 850,
        json_mode: bool = False,
        fast_tier: bool = False,
    ) -> str:
        self.ensure_configured()

        base = self.settings.LLM_BASE_URL.rstrip("/")
        url = f"{base}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.LLM_API_KEY}",
            "Content-Type": "application/json",
        }
        capped_tokens = min(int(max_tokens), int(self.settings.LLM_MAX_OUTPUT_TOKENS or 850))
        models = self._model_candidates(fast_tier=fast_tier)

        try:
            with httpx.Client(timeout=self.settings.LLM_TIMEOUT_SECONDS) as client:
                last_exc: Optional[Exception] = None
                for model_idx, model_name in enumerate(models):
                    payload: Dict[str, Any] = {
                        "model": model_name,
                        "messages": messages,
                        "temperature": temperature,
                        "max_tokens": max(200, capped_tokens),
                    }
                    if json_mode:
                        payload["response_format"] = {"type": "json_object"}

                    has_fallback = model_idx < len(models) - 1
                    max_attempts = 4 if has_fallback else 7
                    for attempt in range(max_attempts):
                        resp = client.post(url, headers=headers, json=payload)
                        if resp.status_code == 429:
                            detail = resp.text[:500]
                            otpm_lim = _parse_otpm_limit(detail)
                            if otpm_lim and payload["max_tokens"] >= otpm_lim:
                                payload["max_tokens"] = max(250, otpm_lim - 150)
                            if attempt < max_attempts - 1:
                                parsed_wait = _parse_rate_limit_wait(detail, resp.headers.get("retry-after"), attempt)
                                wait_s = min(30.0, max(3.0 * (attempt + 1), parsed_wait))
                                logger.warning("LLM rate limit (429) on %s; waiting %.1fs...", model_name, wait_s)
                                time.sleep(wait_s)
                                continue
                            if has_fallback:
                                logger.info("Switching to secondary model %s after rate limit on %s", models[model_idx + 1], model_name)
                                break
                        if resp.status_code >= 400 and json_mode and resp.status_code != 404:
                            payload.pop("response_format", None)
                            resp = client.post(url, headers=headers, json=payload)
                        if resp.status_code >= 400 and has_fallback:
                            logger.warning("Model %s returned HTTP %s; trying fallback model...", model_name, resp.status_code)
                            last_exc = httpx.HTTPStatusError("Model error", request=resp.request, response=resp)
                            break
                        try:
                            resp.raise_for_status()
                        except httpx.HTTPStatusError as exc:
                            last_exc = exc
                            raise
                        data = resp.json()
                        content = data["choices"][0]["message"]["content"] or ""
                        cleaned = re.sub(r"<think>[\s\S]*?</think>", "", content, flags=re.I).strip()
                        if not cleaned and has_fallback:
                            logger.warning("Model %s returned empty content; trying fallback model...", model_name)
                            break
                        return cleaned
                if last_exc:
                    raise last_exc
                raise LLMRequestError("LLM rate limit retries exhausted.")
        except httpx.HTTPStatusError as exc:
            detail = exc.response.text[:400] if exc.response is not None else str(exc)
            logger.error("LLM HTTP error (%s): %s", exc.response.status_code if exc.response else "?", detail)
            raise LLMRequestError(f"LLM API returned HTTP {exc.response.status_code}: {detail}") from exc
        except Exception as exc:
            logger.error("LLM request failed: %s", exc)
            raise LLMRequestError(f"Failed to contact LLM provider '{self.settings.LLM_PROVIDER}': {exc}") from exc

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
        max_tokens: int = 850,
        fast_tier: bool = False,
    ) -> Any:
        raw = self.chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
            json_mode=True,
            fast_tier=fast_tier,
        )
        try:
            return _extract_json_block(raw)
        except Exception as exc:
            raise LLMRequestError(f"LLM did not return valid JSON: {exc}") from exc

    def create_embeddings(self, texts: List[str]) -> Optional[List[List[float]]]:
        """Optional API-based embeddings if LLM_EMBEDDING_MODEL is configured."""
        if not self.is_configured or not (self.settings.LLM_EMBEDDING_MODEL or "").strip():
            return None
        base = self.settings.LLM_BASE_URL.rstrip("/")
        url = f"{base}/embeddings"
        headers = {
            "Authorization": f"Bearer {self.settings.LLM_API_KEY}",
            "Content-Type": "application/json",
        }
        try:
            with httpx.Client(timeout=self.settings.LLM_TIMEOUT_SECONDS) as client:
                resp = client.post(
                    url,
                    headers=headers,
                    json={"model": self.settings.LLM_EMBEDDING_MODEL, "input": texts},
                )
                resp.raise_for_status()
                data = resp.json()
                return [item["embedding"] for item in data["data"]]
        except Exception as exc:
            logger.warning("API embedding call failed, falling back to local semantic embeddings: %s", exc)
            return None
