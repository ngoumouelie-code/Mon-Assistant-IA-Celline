from __future__ import annotations

import threading

import pyttsx3


class Speaker:
    def __init__(self, voice_name: str = "", rate: int = 175) -> None:
        self.engine = pyttsx3.init()
        self.engine.setProperty("rate", rate)
        if voice_name:
            for voice in self.engine.getProperty("voices"):
                if voice_name.lower() in voice.name.lower():
                    self.engine.setProperty("voice", voice.id)
                    break
        self._lock = threading.Lock()

    def say(self, text: str) -> None:
        print(f"Celline: {text}")
        with self._lock:
            self.engine.say(text)
            self.engine.runAndWait()
