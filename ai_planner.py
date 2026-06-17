from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from pathlib import Path

import requests

logger = logging.getLogger(__name__)


@dataclass
class AIPlan:
    action: str
    params: dict
    confidence: float = 0.0
    provider: str = "local"


class HybridAIPlanner:
    def __init__(self, config: dict) -> None:
        self.provider = config.get("provider", "gemini")
        self.timeout = int(config.get("timeout", 20))
        self.fallback_provider = config.get("fallback_provider", "ollama")
        self.gemini_model = config.get("gemini_model", "gemini-2.0-flash")
        self.gemini_key_env = config.get("gemini_api_key_env", "GEMINI_API_KEY")
        self.ollama_model = config.get("ollama_model", "llama3.2")
        self.ollama_base_url = config.get("ollama_base_url", "http://localhost:11434").rstrip("/")
        self._load_env_file()

    def plan(self, command: str) -> AIPlan | None:
        planners = [self.provider]
        if self.fallback_provider and self.fallback_provider not in planners:
            planners.append(self.fallback_provider)
        for provider in planners:
            plan = self._plan_gemini(command) if provider == "gemini" else self._plan_ollama(command)
            if plan:
                plan.provider = provider
                return plan
        return None

    def _plan_gemini(self, command: str) -> AIPlan | None:
        api_key = os.getenv(self.gemini_key_env, "").strip()
        if not api_key:
            logger.info("Clé Gemini absente.")
            return None
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.gemini_model}:generateContent"
        payload = {
            "contents": [{"role": "user", "parts": [{"text": f"{self._system_prompt()}\n\nCommande: {command}"}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json"},
        }
        try:
            response = requests.post(url, params={"key": api_key}, json=payload, timeout=self.timeout)
            response.raise_for_status()
            text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
            return self._parse_plan(text)
        except requests.RequestException as exc:
            logger.warning("Gemini indisponible: %s", exc)
            return None
        except Exception as exc:
            logger.warning("Réponse Gemini invalide: %s", exc, exc_info=True)
            return None

    def _plan_ollama(self, command: str) -> AIPlan | None:
        payload = {
            "model": self.ollama_model,
            "stream": False,
            "format": "json",
            "messages": [
                {"role": "system", "content": self._system_prompt()},
                {"role": "user", "content": command},
            ],
            "options": {"temperature": 0},
        }
        try:
            response = requests.post(f"{self.ollama_base_url}/api/chat", json=payload, timeout=self.timeout)
            response.raise_for_status()
            return self._parse_plan(response.json().get("message", {}).get("content", "{}"))
        except requests.RequestException as exc:
            logger.info("Ollama indisponible: %s", exc)
            return None
        except Exception as exc:
            logger.warning("Réponse Ollama invalide: %s", exc, exc_info=True)
            return None

    def _parse_plan(self, raw: str) -> AIPlan | None:
        data = json.loads(raw)
        action = str(data.get("action", "unknown")).strip()
        params = data.get("params", {})
        confidence = float(data.get("confidence", 0))
        allowed = {
            "create_folder", "create_file", "move", "copy", "rename", "delete", "search",
            "open", "read", "write", "organize", "list_folder", "analyze_folder",
            "memory_summary", "list_aliases", "list_paths", "stats",
            "system_info", "time", "thanks", "exit",
        }
        if action not in allowed or not isinstance(params, dict) or confidence < 0.45:
            return None
        return AIPlan(action=action, params=params, confidence=confidence)

    def _load_env_file(self) -> None:
        env_file = Path(".env.local")
        if not env_file.exists():
            return
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not line.strip() or line.lstrip().startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))

    def _system_prompt(self) -> str:
        return """
Tu convertis une commande française en JSON strict pour un assistant local nommé Celline.
Réponds uniquement avec un objet JSON: {"action":"...","params":{...},"confidence":0.0}

Actions autorisées:
- create_folder: {"path":"emplacement ou nom"}
- create_file: {"path":"emplacement ou nom"}
- move: {"source":"...", "destination":"..."}
- copy: {"source":"...", "destination":"..."}
- rename: {"source":"...", "new_name":"..."}
- delete: {"target":"...", "permanent":false}
- search: {"pattern":"...", "location":"..."}
- open: {"target":"..."}
- read: {"target":"..."}
- write: {"target":"...", "content":"..."}
- organize: {"folder":"..."}
- list_folder: {"folder":"..."}
- analyze_folder: {"folder":"..."}
- memory_summary: {}
- list_aliases: {}
- list_paths: {}
- stats: {}
- system_info: {"topic":"summary|os|disk|memory|cpu|battery|network"}
- time: {}
- thanks: {}
- exit: {}

Règles:
- Ne propose jamais d'action hors liste.
- Ne crée pas de scripts, commandes shell ou code.
- Pour une suppression, utilise delete avec permanent=false sauf demande explicite.
- Si la demande est ambiguë ou dangereuse, réponds {"action":"unknown","params":{},"confidence":0}.
""".strip()
