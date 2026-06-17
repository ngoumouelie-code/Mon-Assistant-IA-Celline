from __future__ import annotations

import json
import logging
from pathlib import Path

import speech_recognition as sr

logger = logging.getLogger(__name__)

DEFAULT_CONFIG = {
    "wake_word": "dis assistant",
    "natural_triggers": ["bonjour", "salut", "coucou"],
    "default_root": "~",
    "stt_engine": "google",
    "tts_engine": "gtts",
    "language": "fr-FR",
    "confirm_deletion": True,
    "confirm_bulk_ops": True,
    "database_path": "learning.db",
    "log_file": "assistant.log",
}


def load_config(path: str | Path = "config.json") -> dict:
    config_path = Path(path)
    if not config_path.exists():
        config_path.write_text(json.dumps(DEFAULT_CONFIG, indent=2, ensure_ascii=False), encoding="utf-8")
        return DEFAULT_CONFIG.copy()
    data = json.loads(config_path.read_text(encoding="utf-8"))
    return {**DEFAULT_CONFIG, **data}


class Listener:
    def __init__(self, engine: str = "google", language: str = "fr-FR") -> None:
        self.engine = engine
        self.language = language
        self.recognizer = sr.Recognizer()
        self.microphone: sr.Microphone | None = None
        self._init_microphone()

    def _init_microphone(self) -> None:
        try:
            self.microphone = sr.Microphone()
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.8)
            logger.info("Microphone prêt.")
        except Exception as exc:
            self.microphone = None
            logger.error("Microphone indisponible: %s", exc, exc_info=True)

    def listen(self, timeout: int = 5, phrase_time_limit: int = 10) -> str | None:
        if not self.microphone:
            return None
        try:
            with self.microphone as source:
                audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            if self.engine == "sphinx":
                return self.recognizer.recognize_sphinx(audio, language=self.language).lower()
            return self.recognizer.recognize_google(audio, language=self.language).lower()
        except (sr.WaitTimeoutError, sr.UnknownValueError):
            return None
        except sr.RequestError as exc:
            logger.error("Erreur STT: %s", exc)
            return None
        except Exception as exc:
            logger.error("Erreur d'écoute: %s", exc, exc_info=True)
            return None
