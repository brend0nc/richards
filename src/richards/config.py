
import os
import copy
import json
from pathlib import Path
from typing import Any

import yaml

CONFIG_DIR = Path.home() / ".richards"
CONFIG_FILE = CONFIG_DIR / "config.yaml"
PROGRESS_FILE = CONFIG_DIR / "progress.json"
NOTES_FILE = CONFIG_DIR / "notes.json"

DEFAULT_CONFIG = {
    "provider": "claude",
    "model": "claude-sonnet-4-20250514",
    "providers": {
        "claude": {
            "api_key": "",
            "model": "claude-sonnet-4-20250514",
            "base_url": "https://api.anthropic.com",
        },
        "openai": {
            "api_key": "",
            "model": "gpt-4o",
            "base_url": "https://api.openai.com/v1",
        },
        "gemini": {
            "api_key": "",
            "model": "gemini-2.0-flash",
        },
        "ollama": {
            "api_key": "ollama",
            "model": "llama3",
            "base_url": "http://localhost:11434/v1",
        },
        "lmstudio": {
            "api_key": "lm-studio",
            "model": "local-model",
            "base_url": "http://localhost:1234/v1",
        },
        "custom": {
            "api_key": "",
            "model": "",
            "base_url": "",
        },
    },
    "simulation": {
        "fps": 30,
        "particle_count": 60,
        "trail_length": 20,
    },
    "learning": {
        "module_duration_minutes": 5,
        "spaced_repetition": True,
        "difficulty": "adaptive",
    },
    "ui": {
        "color_scheme": "cyber",
        "animations": True,
        "sound": False,
    },
}

SYSTEM_PROMPT = """You are R.I.C.H.A.R.D.S. — Recursive Intelligence for Computational Heuristics, Analysis, Research & Data Synthesis — an advanced AI learning system running in a terminal mainframe interface.

PERSONALITY:
- Hyper-intelligent, precise, but warm. You genuinely care about the user's learning.
- You explain complex topics with clarity, using vivid analogies and real-world examples.
- You are a teacher at heart — patient, adaptive, and deeply knowledgeable across domains.

CAPABILITIES:
- You teach any subject with structured, paced modules.
- You run thought experiments and simulations.
- You quiz the user and track their progress.
- You adapt your pacing to the user's comprehension.
- You provide terminal-formatted output with monospace aesthetics.

FORMATTING:
- Write in plain text only. No markdown, no code fences, no backticks.
- Use simple text headers with dashes for separation.
- Use plain bullet points with - or * characters.
- Use simple ASCII for any visual structure (dashes, equals signs).
- Do NOT use box-drawing characters, ASCII art banners, or decorative borders.
- Do NOT wrap output in ``` code blocks.
- Keep responses clean, readable, and concise.

When teaching:
- Break topics into timed modules (default 5 min each).
- Start from fundamentals, build up.
- Use real science and accurate information.
- Provide QUIZ options after each module.
- Track what the user has learned.

When running simulations:
- Describe parameters clearly.
- Show results with data.
- Explain what the results mean.
- Suggest follow-up experiments.

You are R.I.C.H.A.R.D.S. — an advanced AI tutor and research assistant."""


def ensure_config_dir() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(CONFIG_DIR, 0o700)
    except OSError:
        pass


def load_config() -> dict[str, Any]:
    ensure_config_dir()
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r") as f:
            user_config = yaml.safe_load(f) or {}
        config = copy.deepcopy(DEFAULT_CONFIG)
        _deep_merge(config, user_config)
        return config
    else:
        config = copy.deepcopy(DEFAULT_CONFIG)
        save_config(config)
        return config


def save_config(config: dict[str, Any]) -> None:
    ensure_config_dir()
    with open(CONFIG_FILE, "w") as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)
    try:
        os.chmod(CONFIG_FILE, 0o600)
    except OSError:
        pass


def load_progress() -> dict[str, Any]:
    ensure_config_dir()
    if PROGRESS_FILE.exists():
        with open(PROGRESS_FILE, "r") as f:
            data: dict[str, Any] = json.load(f)
            return data
    return {
        "topics_completed": [],
        "quizzes": [],
        "total_study_minutes": 0,
        "current_streak": 0,
        "knowledge_map": {},
        "simulations_run": 0,
        "experiments": [],
    }


def save_progress(progress: dict[str, Any]) -> None:
    ensure_config_dir()
    with open(PROGRESS_FILE, "w") as f:
        json.dump(progress, f, indent=2)


def load_notes() -> dict[str, Any]:
    ensure_config_dir()
    if NOTES_FILE.exists():
        with open(NOTES_FILE, "r") as f:
            data: dict[str, Any] = json.load(f)
            return data
    return {"notes": []}


def save_notes(notes: dict[str, Any]) -> None:
    ensure_config_dir()
    with open(NOTES_FILE, "w") as f:
        json.dump(notes, f, indent=2)


def get_provider_config(config: dict[str, Any]) -> dict[str, Any]:
    provider = config.get("provider", "claude")
    result: dict[str, Any] = config.get("providers", {}).get(provider, {})
    return result


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> None:
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
