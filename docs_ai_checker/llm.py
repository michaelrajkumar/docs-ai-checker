"""The one place that talks to the Claude API."""

import json
import os
from dataclasses import dataclass

import anthropic

DEFAULT_MODEL = "claude-opus-5-5"
DEFAULT_EFFORT = "medium"


class LLMError(Exception):
    """A Claude call failed in a way the caller should report, not crash on."""


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0

    def add(self, usage) -> None:
        self.input_tokens += usage.input_tokens or 0
        self.output_tokens += usage.output_tokens or 0
        self.cache_read_tokens += usage.cache_read_input_tokens or 0
        self.cache_write_tokens += usage.cache_creation_input_tokens or 0

    def summary(self) -> str:
        return (
            f"tokens: {self.input_tokens:,} input, {self.output_tokens:,} output, "
            f"{self.cache_read_tokens:,} read from cache, {self.cache_write_tokens:,} written to cache"
        )


class Claude:
    def __init__(self, model: str = DEFAULT_MODEL, effort: str = DEFAULT_EFFORT):
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise LLMError("ANTHROPIC_API_KEY is not set. Export your API key and try again.")
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.effort = effort
        self.usage = Usage()

    def ask_json(self, system: list[dict], prompt: str, schema: dict) -> dict:
        """Send one request and return Claude's reply parsed against `schema`.

        `system` is a list of text blocks; mark the large, unchanging one with
        cache_control so repeated calls reuse it from the prompt cache.
        """
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=16000,
                system=system,
                messages=[{"role": "user", "content": prompt}],
                output_config={
                    "effort": self.effort,
                    "format": {"type": "json_schema", "schema": schema},
                },
                # If the model declines for policy reasons, let the API retry on
                # its default fallback model instead of failing the question.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except anthropic.AuthenticationError:
            raise LLMError("The API key was rejected. Check ANTHROPIC_API_KEY.")
        except anthropic.NotFoundError:
            raise LLMError(f"Model not found: {self.model}")
        except anthropic.BadRequestError as e:
            raise LLMError(f"Bad request: {e.message}")
        except anthropic.RateLimitError:
            raise LLMError("Rate limited, even after the SDK's retries. Try again later.")
        except anthropic.APIStatusError as e:
            raise LLMError(f"API error {e.status_code}: {e.message}")
        except anthropic.APIConnectionError:
            raise LLMError("Could not reach the Claude API. Check your network.")

        self.usage.add(response.usage)

        if response.stop_reason == "refusal":
            raise LLMError("Claude declined to answer this request.")
        if response.stop_reason == "max_tokens":
            raise LLMError("The reply was cut off at max_tokens.")

        text = next((b.text for b in response.content if b.type == "text"), None)
        if text is None:
            raise LLMError("The reply contained no text.")
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            raise LLMError("The reply was not valid JSON.")
