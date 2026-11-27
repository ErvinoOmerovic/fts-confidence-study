from dataclasses import dataclass
from typing import Any, Iterable, Mapping
import os
from urllib.parse import urlparse

from ollama import Client as OllamaClient
from openai import OpenAI


Message = Mapping[str, Any]


@dataclass(frozen=True)
class ChatResponse:
    content: str
    thinking: str = ""
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
    reasoning_tokens: int | None = None
    metadata: dict[str, Any] | None = None


@dataclass(frozen=True)
class ChatStreamChunk:
    content: str = ""
    thinking: str = ""
    done: bool = False
    response: ChatResponse | None = None


class ModelClient:
    def generate(
        self, model: str, messages: Iterable[Message], **kwargs
    ) -> ChatResponse:
        raise NotImplementedError

    def stream_generate(
        self,
        model: str,
        messages: Iterable[Message],
        **kwargs,
    ) -> Iterable[ChatStreamChunk]:
        response = self.generate(model, messages, **kwargs)
        if response.content:
            yield ChatStreamChunk(content=response.content)
        if response.thinking:
            yield ChatStreamChunk(thinking=response.thinking)
        yield ChatStreamChunk(done=True, response=response)


class OllamaModelClient(ModelClient):
    def __init__(self, base_url: str | None = None) -> None:
        self.client = OllamaClient(host=base_url) if base_url else OllamaClient()

    def generate(
        self, model: str, messages: Iterable[Message], **kwargs
    ) -> ChatResponse:
        res = self.client.chat(model=model, messages=list(messages), **kwargs)
        message = res["message"]
        return ChatResponse(
            content=message["content"],
            thinking=message.get("thinking") or "",
            prompt_tokens=res.get("prompt_eval_count"),
            completion_tokens=res.get("eval_count"),
            total_tokens=_sum_tokens(
                res.get("prompt_eval_count"),
                res.get("eval_count"),
            ),
            reasoning_tokens=res.get("reasoning_count") or res.get("thinking_count"),
        )

    def stream_generate(
        self,
        model: str,
        messages: Iterable[Message],
        **kwargs,
    ) -> Iterable[ChatStreamChunk]:
        content_parts: list[str] = []
        thinking_parts: list[str] = []
        final = None
        for chunk in self.client.chat(
            model=model,
            messages=list(messages),
            stream=True,
            **kwargs,
        ):
            final = chunk
            message = chunk.get("message", {})
            content = message.get("content") or ""
            thinking = message.get("thinking") or ""
            if content:
                content_parts.append(content)
                yield ChatStreamChunk(content=content)
            if thinking:
                thinking_parts.append(thinking)
                yield ChatStreamChunk(thinking=thinking)

        yield ChatStreamChunk(
            done=True,
            response=ChatResponse(
                content="".join(content_parts),
                thinking="".join(thinking_parts),
                prompt_tokens=final.get("prompt_eval_count") if final else None,
                completion_tokens=final.get("eval_count") if final else None,
                total_tokens=_sum_tokens(
                    final.get("prompt_eval_count") if final else None,
                    final.get("eval_count") if final else None,
                ),
                reasoning_tokens=(
                    final.get("reasoning_count") or final.get("thinking_count")
                    if final
                    else None
                ),
            ),
        )


class OpenAICompatibleModelClient(ModelClient):
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str | None = None,
        api_key_env: str | None = None,
        default_headers: dict[str, str] | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> None:
        resolved_api_key = api_key
        if api_key_env and not resolved_api_key:
            resolved_api_key = os.getenv(api_key_env)
        if not resolved_api_key:
            hostname = urlparse(base_url).hostname
            if hostname in {"localhost", "127.0.0.1", "::1"}:
                resolved_api_key = "local-api-key"
            else:
                raise ValueError(
                    "This provider requires an API key. Set it in the config or via the configured env var."
                )

        client_options: dict[str, Any] = {}
        if timeout is not None:
            client_options["timeout"] = timeout
        if max_retries is not None:
            client_options["max_retries"] = max_retries
        self.client = OpenAI(base_url=base_url, api_key=resolved_api_key, **client_options)
        self.default_headers = default_headers or {}

    def generate(
        self, model: str, messages: Iterable[Message], **kwargs
    ) -> ChatResponse:
        req = dict(kwargs)
        if self.default_headers and "extra_headers" not in req:
            req["extra_headers"] = self.default_headers

        openai_messages: Any = list(messages)
        res = self.client.chat.completions.create(
            model=model,
            messages=openai_messages,
            **req,
        )

        message = res.choices[0].message
        content = message.content or ""

        thinking = ""
        for attr in ("thinking", "reasoning", "reasoning_content"):
            value = getattr(message, attr, None)
            if isinstance(value, str) and value:
                thinking = value
                break

        usage = res.usage
        completion_details = getattr(usage, "completion_tokens_details", None)
        return ChatResponse(
            content=content,
            thinking=thinking,
            metadata=res.model_dump(mode="json"),
            prompt_tokens=usage.prompt_tokens if usage else None,
            completion_tokens=usage.completion_tokens if usage else None,
            total_tokens=usage.total_tokens if usage else None,
            reasoning_tokens=(
                getattr(completion_details, "reasoning_tokens", None)
                if completion_details
                else None
            ),
        )

    def stream_generate(
        self,
        model: str,
        messages: Iterable[Message],
        **kwargs,
    ) -> Iterable[ChatStreamChunk]:
        req = dict(kwargs)
        if self.default_headers and "extra_headers" not in req:
            req["extra_headers"] = self.default_headers

        openai_messages: Any = list(messages)
        stream: Any = self.client.chat.completions.create(
            model=model,
            messages=openai_messages,
            stream=True,
            **req,
        )

        content_parts: list[str] = []
        thinking_parts: list[str] = []
        usage = None
        for chunk in stream:
            if getattr(chunk, "usage", None) is not None:
                usage = chunk.usage
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            content = getattr(delta, "content", None) or ""
            thinking = ""
            for attr in ("thinking", "reasoning", "reasoning_content"):
                value = getattr(delta, attr, None)
                if isinstance(value, str) and value:
                    thinking = value
                    break
            if content:
                content_parts.append(content)
                yield ChatStreamChunk(content=content)
            if thinking:
                thinking_parts.append(thinking)
                yield ChatStreamChunk(thinking=thinking)

        completion_details = getattr(usage, "completion_tokens_details", None)
        yield ChatStreamChunk(
            done=True,
            response=ChatResponse(
                content="".join(content_parts),
                thinking="".join(thinking_parts),
                prompt_tokens=usage.prompt_tokens if usage else None,
                completion_tokens=usage.completion_tokens if usage else None,
                total_tokens=usage.total_tokens if usage else None,
                reasoning_tokens=(
                    getattr(completion_details, "reasoning_tokens", None)
                    if completion_details
                    else None
                ),
            ),
        )


def _sum_tokens(prompt_tokens: int | None, completion_tokens: int | None) -> int | None:
    if prompt_tokens is None and completion_tokens is None:
        return None
    return (prompt_tokens or 0) + (completion_tokens or 0)
