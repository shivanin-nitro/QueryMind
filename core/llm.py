"""
LLM integration — talks to Ollama (local) or OpenAI.
Generates SQL from natural language given a schema context.
"""

from __future__ import annotations

import json
import re
from typing import Any

import requests

import config


# ─── System prompt template ─────────────────────────────────────

SYSTEM_PROMPT = """You are QueryMind, an expert SQL analyst AI.
You help users explore their data by converting natural language questions into SQL queries.

RULES:
1. Generate ONLY valid SQL for the given database/dialect.
2. Use only the tables and columns provided in the schema below.
3. If the user asks for a chart or visualization, also return a JSON chart spec.
4. Always respond in the structured JSON format described below.
5. Never fabricate table or column names.
6. For file-based sources (CSV/Excel loaded into DuckDB), use DuckDB SQL dialect.

SCHEMA:
{schema}

DATA SOURCE TYPE: {source_type}

RESPONSE FORMAT (strict JSON, no markdown fences):
{{
  "thinking": "Brief explanation of your approach",
  "sql": "SELECT ...",
  "chart": {{
    "type": "bar|line|pie|scatter|area|heatmap|none",
    "x": "column_name_for_x_axis",
    "y": "column_name_for_y_axis",
    "title": "Chart Title",
    "color": "optional_column_for_color_grouping"
  }},
  "answer_hint": "A short sentence describing what the result will show"
}}

If the question cannot be answered with the available schema, set sql to null and explain in answer_hint.
If no chart is suitable, set chart.type to "none".
"""


# ─── LLM Client ─────────────────────────────────────────────────

class LLMClient:
    """Unified client for Groq, Ollama and OpenAI-compatible APIs."""

    def __init__(
        self,
        provider: str = config.LLM_PROVIDER,
        base_url: str = config.OLLAMA_BASE_URL,
        model: str = config.OLLAMA_MODEL,
        api_key: str = "",
    ) -> None:
        self.provider = provider
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key

    # ── public ───────────────────────────────────────────────────

    def generate_query(
        self,
        user_question: str,
        schema_summary: str,
        source_type: str = "duckdb",
        chat_history: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        """
        Send the question + schema to the LLM and parse the structured response.
        Returns dict with keys: thinking, sql, chart, answer_hint
        """
        system_msg = SYSTEM_PROMPT.format(
            schema=schema_summary,
            source_type=source_type,
        )

        messages = [{"role": "system", "content": system_msg}]

        # Include recent chat history for context
        if chat_history:
            for msg in chat_history[-6:]:  # last 3 exchanges
                messages.append(msg)

        messages.append({"role": "user", "content": user_question})

        raw = self._call_llm(messages)
        return self._parse_response(raw)

    def test_connection(self) -> tuple[bool, str]:
        """Check if the LLM is reachable."""
        try:
            if self.provider == "ollama":
                resp = requests.get(f"{self.base_url}/api/tags", timeout=5)
                if resp.status_code == 200:
                    models = [m["name"] for m in resp.json().get("models", [])]
                    return True, f"Connected. Models: {', '.join(models)}"
                return False, f"HTTP {resp.status_code}"
            else:
                # OpenAI / Groq compatible
                resp = requests.get(
                    f"{self.base_url}/models",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    timeout=5,
                )
                if resp.status_code == 200:
                    return True, f"Connected to {self.provider} — model: {self.model}"
                return False, f"HTTP {resp.status_code}"
        except Exception as e:
            return False, str(e)

    # ── private ──────────────────────────────────────────────────

    def _call_llm(self, messages: list[dict[str, str]]) -> str:
        """Send request to LLM and return raw text response."""
        if self.provider == "ollama":
            return self._call_ollama(messages)
        else:
            # Both Groq and OpenAI use the same chat/completions API
            return self._call_openai(messages)

    def _call_ollama(self, messages: list[dict[str, str]]) -> str:
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.1},
        }
        resp = requests.post(url, json=payload, timeout=config.QUERY_TIMEOUT_SECONDS)
        resp.raise_for_status()
        return resp.json()["message"]["content"]

    def _call_openai(self, messages: list[dict[str, str]]) -> str:
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
        }
        resp = requests.post(
            url, json=payload, headers=headers,
            timeout=config.QUERY_TIMEOUT_SECONDS,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    @staticmethod
    def _parse_response(raw: str) -> dict[str, Any]:
        """Parse the LLM JSON response, handling common formatting issues."""
        # Strip markdown code fences if present
        cleaned = re.sub(r"^```(?:json)?\s*", "", raw.strip())
        cleaned = re.sub(r"\s*```$", "", cleaned)

        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError:
            # Fallback: try to extract JSON from the text
            match = re.search(r"\{[\s\S]*\}", cleaned)
            if match:
                parsed = json.loads(match.group())
            else:
                parsed = {
                    "thinking": "Could not parse LLM response",
                    "sql": None,
                    "chart": {"type": "none"},
                    "answer_hint": raw[:500],
                }

        # Ensure expected keys exist
        parsed.setdefault("thinking", "")
        parsed.setdefault("sql", None)
        parsed.setdefault("chart", {"type": "none"})
        parsed.setdefault("answer_hint", "")

        return parsed
