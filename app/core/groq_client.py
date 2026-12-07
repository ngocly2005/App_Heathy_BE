"""Backend-only Groq adapter for meal chat and food-photo estimates."""

import base64
import json
import logging
import re
from typing import TypeVar

from groq import APIConnectionError, APIError, APIStatusError, APITimeoutError, Groq
from groq.types.chat import ChatCompletionContentPartParam, ChatCompletionMessageParam
from httpx import RequestError, TimeoutException
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.core.ai_errors import AIProviderError

ResponseModel = TypeVar("ResponseModel", bound=BaseModel)
logger = logging.getLogger(__name__)


def ask_groq(
    *,
    system_instruction: str,
    prompt: str,
    response_schema: type[ResponseModel],
    image_data: bytes | None = None,
    image_mime_type: str | None = None,
) -> ResponseModel:
    settings = get_settings()
    model = (settings.groq_vision_model or settings.groq_model) if image_data is not None else settings.groq_model
    api_key = (
        settings.groq_api_key.get_secret_value().strip() if settings.groq_api_key else ""
    )
    if not api_key:
        raise AIProviderError("not_configured")

    content: str | list[ChatCompletionContentPartParam] = prompt
    if image_data is not None:
        if not image_mime_type:
            raise ValueError("image_mime_type is required for image_data")
        encoded = base64.b64encode(image_data).decode("ascii")
        content = [
            {"type": "text", "text": prompt},
            {
                "type": "image_url",
                "image_url": {"url": f"data:{image_mime_type};base64,{encoded}"},
            },
        ]

    # JSON mode guarantees syntax, not our field names or nutrition limits.
    # Supply the existing schema as instructions and validate it locally below.
    messages: list[ChatCompletionMessageParam] = [
        {
            "role": "system",
            "content": (
                f"{system_instruction}\n"
                "Return only a JSON object matching this JSON Schema:\n"
                f"{json.dumps(response_schema.model_json_schema(), ensure_ascii=False)}"
            ),
        },
        {"role": "user", "content": content},
    ]
    try:
        with Groq(
            api_key=api_key,
            base_url="https://api.groq.com",
            timeout=30.0,
            max_retries=0,
        ) as client:
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                response_format={"type": "json_object"},
                temperature=0.2,
                max_completion_tokens=4096,
                # JSON mode already selects a compatible reasoning format. Sending
                # reasoning_format unconditionally rejects non-reasoning chat models.
            )
    except (APIError, RequestError, ValueError) as error:
        # Provider bodies can echo API keys, health context or base64 images.
        # Log only diagnostic metadata, never the exception text or body.
        upstream_status = error.status_code if isinstance(error, APIStatusError) else None
        if isinstance(error, (APITimeoutError, TimeoutException)):
            kind = "timeout"
        elif upstream_status in {401, 403}:
            kind = "authentication"
        elif upstream_status == 404:
            kind = "model_unavailable"
        elif upstream_status == 429:
            kind = "rate_limited"
        elif upstream_status in {400, 413, 422}:
            kind = "request_rejected"
        elif isinstance(error, (APIConnectionError, RequestError)):
            kind = "connection"
        else:
            kind = "provider_unavailable"
        logger.warning(
            "Groq request failed: kind=%s error_type=%s upstream_status_code=%s model=%s",
            kind,
            type(error).__name__,
            upstream_status,
            model,
        )
        raise AIProviderError(kind) from None

    if not response.choices:
        logger.warning("Groq response rejected: kind=empty_response model=%s", model)
        raise AIProviderError("empty_response")
    choice = response.choices[0]
    if choice.finish_reason != "stop" or not choice.message.content:
        kind = "truncated_response" if choice.finish_reason == "length" else "empty_response"
        logger.warning("Groq response rejected: kind=%s model=%s", kind, model)
        raise AIProviderError(kind)

    text = re.sub(r"\A\s*<think>.*?</think>\s*", "", choice.message.content, flags=re.S).strip()
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, flags=re.S | re.I)
    if fenced:
        text = fenced.group(1)
    try:
        return response_schema.model_validate_json(text)
    except ValidationError:
        logger.warning("Groq response rejected: kind=invalid_response model=%s", model)
        raise AIProviderError("invalid_response") from None
