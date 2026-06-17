from __future__ import annotations

import asyncio
import logging
import threading

from assistant import CellineAssistant

logger = logging.getLogger(__name__)


class AssistantController:
    def __init__(self, config: dict) -> None:
        self.config = config
        self.gui = None
        self.assistant: CellineAssistant | None = None
        self.thread: threading.Thread | None = None
        self.loop: asyncio.AbstractEventLoop | None = None
        self.listening_event = threading.Event()
        self.listening_event.set()
        self.is_listening = True

    def set_gui(self, gui) -> None:
        self.gui = gui

    def start(self) -> None:
        if self.thread and self.thread.is_alive():
            return
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()

    def _run_loop(self) -> None:
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.assistant = CellineAssistant(self.config, self.listening_event)
        if self.gui:
            self.assistant.set_callbacks(self.gui.send_message, self.gui.set_status)
        try:
            self.loop.run_until_complete(self.assistant.run())
        except Exception as exc:
            logger.error("Assistant arrêté brutalement: %s", exc, exc_info=True)
            if self.gui:
                self.gui.send_message("assistant", "Une erreur critique est survenue.")
        finally:
            self.loop.close()

    def pause_listening(self) -> None:
        self.listening_event.clear()
        self.is_listening = False

    def resume_listening(self) -> None:
        self.listening_event.set()
        self.is_listening = True
        self.start()

    def set_volume(self, volume: float) -> None:
        if self.assistant:
            self.assistant.speaker.set_volume(volume)

    def submit_text_command(self, command: str) -> None:
        command = command.strip()
        if not command or not self.assistant or not self.loop:
            return
        if self.gui:
            self.gui.send_message("user", command)
        asyncio.run_coroutine_threadsafe(self.assistant.handle_command(command), self.loop)

    def stop(self) -> None:
        if self.assistant:
            self.assistant.shutdown()
        if self.gui:
            self.gui.close()
