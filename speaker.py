from __future__ import annotations

import logging
import os
import tempfile
import time

logger = logging.getLogger(__name__)


class Speaker:
    def __init__(self, engine: str = "gtts", language: str = "fr") -> None:
        self.engine_name = engine
        self.language = language[:2]
        self.volume = 0.7
        self.pyttsx3_engine = None
        self.gtts = None
        self.pygame = None
        self._init_engine(engine)

    def _init_engine(self, engine: str) -> None:
        if engine == "pyttsx3":
            if self._init_pyttsx3():
                return
        if self._init_gtts():
            self.engine_name = "gtts"
        elif self._init_pyttsx3():
            self.engine_name = "pyttsx3"
        else:
            self.engine_name = "mute"
            logger.warning("Aucun moteur TTS disponible, mode muet.")

    def _init_gtts(self) -> bool:
        try:
            from gtts import gTTS
            import pygame

            pygame.mixer.init()
            self.gtts = gTTS
            self.pygame = pygame
            return True
        except Exception as exc:
            logger.warning("gTTS indisponible: %s", exc)
            return False

    def _init_pyttsx3(self) -> bool:
        try:
            import pyttsx3

            self.pyttsx3_engine = pyttsx3.init()
            for voice in self.pyttsx3_engine.getProperty("voices"):
                haystack = f"{voice.id} {voice.name}".lower()
                if "fr" in haystack or "french" in haystack:
                    self.pyttsx3_engine.setProperty("voice", voice.id)
                    break
            self.pyttsx3_engine.setProperty("rate", 155)
            self.pyttsx3_engine.setProperty("volume", self.volume)
            return True
        except Exception as exc:
            logger.warning("pyttsx3 indisponible: %s", exc)
            return False

    def set_volume(self, volume: float) -> None:
        self.volume = max(0.0, min(1.0, volume))
        if self.pyttsx3_engine:
            self.pyttsx3_engine.setProperty("volume", self.volume)

    def say(self, text: str) -> None:
        logger.info("Celline: %s", text)
        if self.engine_name == "gtts" and self.gtts and self.pygame:
            if self._say_gtts(text):
                return
            if self._init_pyttsx3():
                self.engine_name = "pyttsx3"
        if self.engine_name == "pyttsx3" and self.pyttsx3_engine:
            try:
                self.pyttsx3_engine.say(text)
                self.pyttsx3_engine.runAndWait()
            except Exception as exc:
                logger.error("Erreur pyttsx3: %s", exc, exc_info=True)

    def _say_gtts(self, text: str) -> bool:
        tmp_path = ""
        try:
            fd, tmp_path = tempfile.mkstemp(suffix=".mp3")
            os.close(fd)
            self.gtts(text=text, lang=self.language).save(tmp_path)
            self.pygame.mixer.music.set_volume(self.volume)
            self.pygame.mixer.music.load(tmp_path)
            self.pygame.mixer.music.play()
            while self.pygame.mixer.music.get_busy():
                time.sleep(0.05)
            self.pygame.mixer.music.unload()
            return True
        except Exception as exc:
            logger.error("Erreur gTTS: %s", exc, exc_info=True)
            return False
        finally:
            if tmp_path:
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
