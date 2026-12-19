"""OpenAI-compatible and Anthropic over urllib. The key is used for the request and then forgotten."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Iterator
from typing import Any

from .config import Config


class ProviderError(Exception):
    pass


def build(
    cfg: Config, key: str, system: str, user: str, stream: bool = False
) -> tuple[str, dict[str, str], dict[str, Any]]:
    p = cfg.profile
    if p.api == "anthropic":
        body: dict[str, Any] = {
            "model": p.model,
            "max_tokens": p.max_tokens,
            "temperature": cfg.temperature,
            "system": system,
            "messages": [{"role": "user", "content": user}],
            "stream": stream,
        }
        return (
            f"{(p.base_url or 'https://api.anthropic.com').rstrip('/')}/v1/messages",
            {"content-type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01"},
            body,
        )
    body = {
        "model": p.model,
        "max_tokens": p.max_tokens,
        "temperature": cfg.temperature,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "stream": stream,
    }
    if cfg.top_p != 1.0:
        body["top_p"] = cfg.top_p
    return (
        f"{(p.base_url or 'https://api.openai.com/v1').rstrip('/')}/chat/completions",
        {"content-type": "application/json", **({"authorization": f"Bearer {key}"} if key else {})},
        body,
    )


def _open(url: str, headers: dict[str, str], body: dict[str, Any], timeout: float) -> Any:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers)
    try:
        return urllib.request.urlopen(req, timeout=timeout)  # noqa: S310
    except urllib.error.HTTPError as error:
        raise ProviderError(
            f"the model server returned {error.code}: {error.read().decode('utf-8', 'replace')[:300]}"
        ) from error
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise ProviderError(f"cannot reach the model server: {error}") from error


def parse_text(api: str, data: dict[str, Any]) -> str:
    if api == "anthropic":
        return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    return str(((data.get("choices") or [{}])[0].get("message") or {}).get("content") or "")


def parse_stream_line(api: str, line: str) -> str:
    """The text in one server-sent-events line, or an empty string."""
    if not line.startswith("data:"):
        return ""
    raw = line[5:].strip()
    if not raw or raw == "[DONE]":
        return ""
    try:
        ev = json.loads(raw)
    except json.JSONDecodeError:
        return ""
    if api == "anthropic":
        return str(ev.get("delta", {}).get("text", "")) if ev.get("type") == "content_block_delta" else ""
    return str((((ev.get("choices") or [{}])[0]).get("delta") or {}).get("content") or "")


def complete(cfg: Config, key: str, system: str, user: str, timeout: float = 120) -> str:
    url, headers, body = build(cfg, key, system, user)
    with _open(url, headers, body, timeout) as resp:
        try:
            return parse_text(cfg.profile.api, json.load(resp)).strip()
        except json.JSONDecodeError as error:
            raise ProviderError(f"the server did not return JSON: {error}") from error


def stream(cfg: Config, key: str, system: str, user: str, timeout: float = 120) -> Iterator[str]:
    url, headers, body = build(cfg, key, system, user, stream=True)
    with _open(url, headers, body, timeout) as resp:
        for raw in resp:
            chunk = parse_stream_line(cfg.profile.api, raw.decode("utf-8", "replace").strip())
            if chunk:
                yield chunk
