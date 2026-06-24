
from __future__ import annotations

import os
import json
from typing import Any, Generator
from .config import SYSTEM_PROMPT


class AIProvider:

    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.conversation_history: list[dict[str, Any]] = []
        self.system_prompt = SYSTEM_PROMPT

    def add_context(self, context: str) -> None:
        self.system_prompt = SYSTEM_PROMPT + "\n\n" + context

    def chat(self, message: str) -> str:
        raise NotImplementedError

    def stream(self, message: str) -> Generator[str, None, None]:
        yield self.chat(message)

    def reset_history(self) -> None:
        self.conversation_history = []


class ClaudeProvider(AIProvider):

    def __init__(self, config: dict[str, Any]):
        super().__init__(config)
        try:
            from anthropic import Anthropic
            api_key = config.get("api_key") or os.environ.get("ANTHROPIC_API_KEY", "")
            self.client = Anthropic(api_key=api_key)
            self.model = config.get("model", "claude-sonnet-4-20250514")
            self.available = True
        except Exception as e:
            self.available = False
            self.error = str(e)

    def chat(self, message: str) -> str:
        if not self.available:
            return f"[Claude unavailable: {self.error}]"
        self.conversation_history.append({"role": "user", "content": message})
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=self.system_prompt,
                messages=self.conversation_history,  # type: ignore[arg-type]
            )
            reply = response.content[0].text  # type: ignore[union-attr]
            self.conversation_history.append({"role": "assistant", "content": reply})
            return reply
        except Exception as e:
            self.conversation_history.pop()
            return f"[Claude error: {e}]"

    def stream(self, message: str) -> Generator[str, None, None]:
        if not self.available:
            yield f"[Claude unavailable: {self.error}]"
            return
        self.conversation_history.append({"role": "user", "content": message})
        try:
            full_reply = ""
            with self.client.messages.stream(
                model=self.model,
                max_tokens=4096,
                system=self.system_prompt,
                messages=self.conversation_history,  # type: ignore[arg-type]
            ) as stream:
                for text in stream.text_stream:
                    full_reply += text
                    yield text
            self.conversation_history.append({"role": "assistant", "content": full_reply})
        except Exception as e:
            self.conversation_history.pop()
            yield f"[Claude error: {e}]"


class OpenAIProvider(AIProvider):

    def __init__(self, config: dict[str, Any]):
        super().__init__(config)
        try:
            from openai import OpenAI
            api_key = config.get("api_key") or os.environ.get("OPENAI_API_KEY", "")
            base_url = config.get("base_url", "https://api.openai.com/v1")
            self.client = OpenAI(api_key=api_key, base_url=base_url)
            self.model = config.get("model", "gpt-4o")
            self.available = True
        except Exception as e:
            self.available = False
            self.error = str(e)

    def chat(self, message: str) -> str:
        if not self.available:
            return f"[OpenAI-compatible provider unavailable: {self.error}]"
        self.conversation_history.append({"role": "user", "content": message})
        try:
            messages = [{"role": "system", "content": self.system_prompt}] + self.conversation_history
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=4096,
            )
            reply = response.choices[0].message.content
            self.conversation_history.append({"role": "assistant", "content": reply})
            return reply  # type: ignore[return-value]
        except Exception as e:
            self.conversation_history.pop()
            return f"[Provider error: {e}]"

    def stream(self, message: str) -> Generator[str, None, None]:
        if not self.available:
            yield f"[OpenAI-compatible provider unavailable: {self.error}]"
            return
        self.conversation_history.append({"role": "user", "content": message})
        try:
            messages = [{"role": "system", "content": self.system_prompt}] + self.conversation_history
            full_reply = ""
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=4096,
                stream=True,
            )
            for chunk in response:
                if chunk.choices[0].delta.content:
                    text = chunk.choices[0].delta.content
                    full_reply += text
                    yield text
            self.conversation_history.append({"role": "assistant", "content": full_reply})
        except Exception as e:
            self.conversation_history.pop()
            yield f"[Provider error: {e}]"


class GeminiProvider(AIProvider):

    def __init__(self, config: dict[str, Any]):
        super().__init__(config)
        try:
            import google.generativeai as genai
            api_key = config.get("api_key") or os.environ.get("GOOGLE_API_KEY", "")
            genai.configure(api_key=api_key)  # type: ignore[attr-defined]
            self.model = genai.GenerativeModel(  # type: ignore[attr-defined]
                model_name=config.get("model", "gemini-2.0-flash"),
                system_instruction=self.system_prompt,
            )
            self.chat_session = self.model.start_chat(history=[])
            self.available = True
        except Exception as e:
            self.available = False
            self.error = str(e)

    def add_context(self, context: str) -> None:
        super().add_context(context)
        if getattr(self, "available", False):
            import google.generativeai as genai
            self.model = genai.GenerativeModel(  # type: ignore[attr-defined]
                model_name=self.config.get("model", "gemini-2.0-flash"),
                system_instruction=self.system_prompt,
            )
            self.chat_session = self.model.start_chat(history=[])

    def chat(self, message: str) -> str:
        if not self.available:
            return f"[Gemini unavailable: {self.error}]"
        try:
            response = self.chat_session.send_message(message)
            return response.text  # type: ignore[no-any-return]
        except Exception as e:
            return f"[Gemini error: {e}]"

    def stream(self, message: str) -> Generator[str, None, None]:
        if not self.available:
            yield f"[Gemini unavailable: {self.error}]"
            return
        try:
            response = self.chat_session.send_message(message, stream=True)
            for chunk in response:
                if chunk.text:
                    yield chunk.text
        except Exception as e:
            yield f"[Gemini error: {e}]"

    def reset_history(self) -> None:
        if self.available:
            import google.generativeai as genai
            self.chat_session = self.model.start_chat(history=[])


class OfflineProvider(AIProvider):

    def __init__(self, config: dict[str, Any]):
        super().__init__(config)
        self.available = True

    def chat(self, message: str) -> str:
        return self._generate_response(message)

    def _generate_response(self, message: str) -> str:
        lower = message.lower().strip()
        if any(w in lower for w in ["hello", "hi ", "hey", "greet"]):
            return (
                "R.I.C.H.A.R.D.S. mainframe operational. All 47 quantum processing cores online.\n"
                "Note: Running in OFFLINE mode — no AI provider configured.\n"
                "Teaching modules, simulations, and quizzes are fully functional.\n"
                "To enable AI conversation, run: SET PROVIDER <name>"
            )
        if "help" in lower:
            return (
                "Available commands:\n"
                "  TEACH <topic>    — Start a learning module\n"
                "  SIMULATE         — Run physics simulations\n"
                "  ARCHIVE          — Browse knowledge database\n"
                "  QUIZ             — Test your knowledge\n"
                "  DIAGNOSE         — View learning progress\n"
                "  LAB              — Guided experiments\n"
                "  SET PROVIDER     — Configure AI backend\n"
                "  EXIT             — Shut down terminal"
            )
        return (
            "OFFLINE MODE: AI conversation requires a configured provider.\n"
            "Run SET PROVIDER to configure, or use TEACH, SIMULATE, QUIZ, LAB commands."
        )


def create_provider(config: dict[str, Any]) -> AIProvider:
    provider_name = config.get("provider", "claude")
    provider_config = config.get("providers", {}).get(provider_name, {})

    if provider_name == "claude":
        return ClaudeProvider(provider_config)
    elif provider_name in ("openai", "ollama", "lmstudio", "custom"):
        return OpenAIProvider(provider_config)
    elif provider_name == "gemini":
        return GeminiProvider(provider_config)
    else:
        return OfflineProvider(provider_config)
