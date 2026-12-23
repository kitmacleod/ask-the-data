"""Which models can be used, and how to call them.

Cloudflare, Anthropic and many others accept the same "chat completions" request,
so changing model means changing an address, a key and a name, not the code.
"""
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass


class ModelError(Exception):
    """The model service refused the request or could not be reached."""


class LostReply(ModelError):
    """The request went out but no usable reply came back, so it may have been charged."""


@dataclass(frozen=True)
class Model:
    name: str
    url: str
    key_variable: str
    # Cloudflare neurons per million tokens. None means the free allowance doesn't apply.
    neurons_in: float | None = None
    neurons_out: float | None = None

    def neurons(self, tokens_in, tokens_out):
        if self.neurons_in is None:
            return 0.0
        return (tokens_in * self.neurons_in + tokens_out * self.neurons_out) / 1e6


_CLOUDFLARE = "https://api.cloudflare.com/client/v4/accounts/{CLOUDFLARE_ACCOUNT_ID}/ai/v1/chat/completions"


def _workers_ai(name, neurons_in, neurons_out):
    return Model(name, _CLOUDFLARE, "CLOUDFLARE_API_TOKEN", neurons_in, neurons_out)


# Prices: https://developers.cloudflare.com/workers-ai/platform/pricing/ (read 23 December 2026).
MODELS = {
    "gpt-oss-120b": _workers_ai("@cf/openai/gpt-oss-120b", 31818, 68182),
    "gemma-4-26b": _workers_ai("@cf/google/gemma-4-26b-a4b-it", 9091, 27273),
    # Not tried yet: needs Claude API credits, which are paid for.
    "claude-haiku": Model("claude-haiku-5-5", "https://api.anthropic.com/v1/chat/completions", "ANTHROPIC_API_KEY"),
}
DEFAULT_MODEL = "gpt-oss-120b"


def _setting(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise ModelError(f"{name} is not set. The README says where to get it and where to put it.")
    return value


def chat(model, messages, tools, max_tokens):
    """Send the whole conversation and return the service's reply as a dictionary."""
    url = model.url
    if "{CLOUDFLARE_ACCOUNT_ID}" in url:
        url = url.format(CLOUDFLARE_ACCOUNT_ID=_setting("CLOUDFLARE_ACCOUNT_ID"))
    body = {"model": model.name, "messages": messages, "max_tokens": max_tokens}
    if tools:
        body["tools"] = tools
    request = urllib.request.Request(url, json.dumps(body).encode(), headers={
        "Authorization": f"Bearer {_setting(model.key_variable)}",
        "Content-Type": "application/json",
        "User-Agent": "ask-the-data/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=180) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise ModelError(f"{model.name}: the service said {e.code}: {e.read().decode('utf-8', 'replace')[:500]}") from None
    except (OSError, ValueError) as e:
        raise LostReply(f"{model.name}: no usable reply: {e}") from None
