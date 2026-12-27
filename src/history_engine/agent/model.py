"""A chat model that can ask for tools, served by a local Ollama."""

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Protocol

Message = dict[str, Any]


RETRY_TEMPERATURES = (0.0, 0.4, 0.8)


class ModelError(Exception):
    pass


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class Reply:
    # Sent back unchanged so the model sees what it asked for.
    message: Message
    text: str
    calls: list[ToolCall]
    prompt_tokens: int
    output_tokens: int


class ChatModel(Protocol):
    context_tokens: int

    def chat(self, messages: list[Message], tools: list[Message]) -> Reply: ...


class OllamaModel:
    def __init__(
        self, name: str, url: str, context_tokens: int, timeout: float = 300
    ) -> None:
        self.name = name
        self.url = url
        self.context_tokens = context_tokens
        self.timeout = timeout

    def _post(self, body: dict[str, Any]) -> dict[str, Any]:
        # Ollama answers 500 when the model writes a tool call it cannot parse.
        # At temperature 0 it would write the same one again, so retries vary it.
        for temperature in RETRY_TEMPERATURES:
            options = body["options"] | {"temperature": temperature}
            request = urllib.request.Request(
                f"{self.url}/api/chat",
                data=json.dumps(body | {"options": options}).encode(),
                headers={"Content-Type": "application/json"},
            )
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    data: dict[str, Any] = json.load(response)
                    return data
            except urllib.error.HTTPError as error:
                detail = error.read().decode(errors="replace")[:500]
                problem = f"Ollama returned {error.code}: {detail}"
                if error.code != 500:
                    break
            except (urllib.error.URLError, TimeoutError) as error:
                problem = f"could not reach Ollama at {self.url}: {error}"
                break
        raise ModelError(problem)

    def chat(self, messages: list[Message], tools: list[Message]) -> Reply:
        body = {
            "model": self.name,
            "messages": messages,
            "tools": tools,
            "stream": False,
            # Reasoning traces take minutes on a laptop.
            "think": False,
            # Ollama's default context is too small to hold several search results.
            "options": {"num_ctx": self.context_tokens},
        }
        data = self._post(body)
        message = data["message"]
        calls = [
            ToolCall(c["function"]["name"], c["function"].get("arguments") or {})
            for c in message.get("tool_calls") or []
        ]
        return Reply(
            message,
            message.get("content") or "",
            calls,
            data.get("prompt_eval_count", 0),
            data.get("eval_count", 0),
        )
