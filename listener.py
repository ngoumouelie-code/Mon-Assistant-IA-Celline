from __future__ import annotations

import json
from pathlib import Path

import speech_recognition as sr


class Listener:
    def __init__(self, config: dict) -> None:
        self.config = config
        self.recognizer = sr.Recognizer()
        self.language = config.get("language", "fr-FR")
        self.engine = config.get("stt_engine", "speech_recognition")
        self._whisper_model = None

    def listen(self) -> str:
        with sr.Microphone() as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = self.recognizer.listen(
                source,
                timeout=self.config.get("listen_timeout", 6),
                phrase_time_limit=self.config.get("phrase_time_limit", 10),
            )
        return self.transcribe(audio)

    def transcribe(self, audio: sr.AudioData) -> str:
        if self.engine == "whisper":
            return self._transcribe_whisper(audio)
        return self.recognizer.recognize_google(audio, language=self.language).strip()

    def _transcribe_whisper(self, audio: sr.AudioData) -> str:
        import tempfile
        import whisper

        if self._whisper_model is None:
            self._whisper_model = whisper.load_model(self.config.get("whisper_model", "base"))
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp.write(audio.get_wav_data())
            tmp_path = Path(tmp.name)
        try:
            result = self._whisper_model.transcribe(str(tmp_path), language="fr")
            return str(result.get("text", "")).strip()
        finally:
            tmp_path.unlink(missing_ok=True)

    @staticmethod
    def load_config(path: str = "config.json") -> dict:
        return json.loads(Path(path).read_text(encoding="utf-8"))
