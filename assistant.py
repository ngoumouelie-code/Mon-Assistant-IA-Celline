from __future__ import annotations

import asyncio
import logging
from threading import Event

from ai_planner import HybridAIPlanner
from file_manager import FileManager
from learner import Learner
from listener import Listener
from speaker import Speaker

logger = logging.getLogger(__name__)


class CellineAssistant:
    def __init__(self, config: dict, listening_event: Event | None = None) -> None:
        self.config = config
        self.wake_word = config.get("wake_word", "dis assistant").lower()
        self.natural_triggers = config.get("natural_triggers", ["bonjour", "salut", "coucou"])
        self.allow_commands_without_wake = config.get("allow_commands_without_wake", True)
        self.voice_enabled = config.get("voice_enabled", False)
        self.tts_enabled = config.get("tts_enabled", False)
        self.ai_enabled = config.get("ai_planner", {}).get("enabled", True)
        self.listening_event = listening_event or Event()
        self.listening_event.set()
        self.running = True
        self.message_callback = None
        self.status_callback = None
        self.pending_confirmation: str | None = None

        self.listener = Listener(config.get("stt_engine", "google"), config.get("language", "fr-FR")) if self.voice_enabled else None
        self.speaker = Speaker(config.get("tts_engine", "gtts"), config.get("language", "fr-FR")) if self.tts_enabled else None
        self.learner = Learner(config.get("database_path", "learning.db"))
        self.file_manager = FileManager(
            self.learner,
            config.get("default_root", "~"),
            config.get("confirm_deletion", True),
            config.get("confirm_bulk_ops", True),
        )
        self.ai_planner = HybridAIPlanner(config.get("ai_planner", {}))

    def set_callbacks(self, message_callback, status_callback) -> None:
        self.message_callback = message_callback
        self.status_callback = status_callback

    def send_message(self, sender: str, text: str) -> None:
        if self.message_callback:
            self.message_callback(sender, text)

    def set_status(self, status: str, color: str | None = None) -> None:
        if self.status_callback:
            self.status_callback(status, color)

    def speak(self, text: str) -> None:
        self.send_message("assistant", text)
        self.set_status("parle")
        if self.speaker:
            self.speaker.say(text)
        self.set_status("veille")

    def shutdown(self) -> None:
        self.running = False
        logger.info("Arrêt demandé.")

    async def run(self) -> None:
        self.speak("Celline est prête. Mode clavier activé. Tapez aide pour voir les commandes.")
        if not self.voice_enabled:
            while self.running:
                await asyncio.sleep(0.2)
            return

        if not self.listener or not self.listener.microphone:
            self.speak("Je ne détecte pas de microphone. Utilisez la zone de saisie texte.")
            while self.running:
                await asyncio.sleep(0.2)
            return

        while self.running:
            try:
                if not self.listening_event.is_set():
                    await asyncio.sleep(0.2)
                    continue

                self.set_status("écoute")
                heard = await asyncio.to_thread(self.listener.listen, timeout=4, phrase_time_limit=8)
                if not heard:
                    self.set_status("veille")
                    await asyncio.sleep(0.1)
                    continue

                self.send_message("user", heard)
                if any(trigger in heard for trigger in self.natural_triggers) and self.wake_word not in heard:
                    self.speak("Bonjour. Tapez ou dictez votre commande.")
                    continue

                command = heard.replace(self.wake_word, "", 1).strip() if self.wake_word in heard else ""
                if not command and self.allow_commands_without_wake and self.wake_word not in heard:
                    command = heard.strip()
                if command:
                    await self.handle_command(command)
                self.set_status("veille")
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.error("Erreur assistant: %s", exc, exc_info=True)
                self.speak("Une erreur s'est produite, je continue.")
                self.set_status("erreur", "#ff4d6d")

    async def handle_command(self, command: str) -> None:
        lowered = command.lower().strip()
        if self.pending_confirmation:
            if lowered in {"oui", "ok", "confirme", "confirmer", "vas-y"}:
                pending = self.pending_confirmation
                self.pending_confirmation = None
                previous = self.file_manager.confirm_deletion
                self.file_manager.confirm_deletion = False
                try:
                    result, message = self.file_manager.execute_command(pending)
                finally:
                    self.file_manager.confirm_deletion = previous
                if result:
                    self.learner.record_success("command", pending)
                self.speak(message)
                return
            if lowered in {"non", "annule", "annuler", "stop"}:
                self.pending_confirmation = None
                self.speak("Action annulée.")
                return

        enhanced = self.learner.improve_command(command)
        result, message = self.file_manager.execute_command(enhanced)

        if not result and message == "Commande non reconnue." and self.ai_enabled:
            self.set_status("réflexion")
            plan = await asyncio.to_thread(self.ai_planner.plan, enhanced)
            if plan:
                result, message = self.file_manager.execute_plan(plan)
            else:
                message = "Commande non reconnue. L'IA n'a pas fourni de plan utilisable."

        if result == "exit":
            self.speak(message)
            self.shutdown()
            return

        if result == "confirm":
            self.pending_confirmation = enhanced
            self.speak(message)
            self.speak("Tapez oui pour confirmer ou non pour annuler.")
            return

        if result:
            self.learner.record_success("command", enhanced)
            self.speak(message)
            return

        self.learner.record_failure("command", enhanced)
        self.speak(f"Je n'ai pas pu exécuter cette commande. {message}")
        alternative = self.learner.suggest_alternative(enhanced)
        if alternative:
            self.speak(alternative)
