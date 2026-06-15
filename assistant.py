from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass
from pathlib import Path

import speech_recognition as sr

from file_manager import FileManager
from learner import Learner
from listener import Listener
from speaker import Speaker


@dataclass
class CommandResult:
    pattern: str
    message: str
    success: bool = True


class CellineAssistant:
    def __init__(self, config: dict) -> None:
        self.config = config
        self.name = config.get("assistant_name", "Celline")
        self.wake_word = config.get("wake_word", "dis assistant").lower()
        self.listener = Listener(config)
        self.speaker = Speaker(config.get("voice_name", ""), config.get("speech_rate", 175))
        self.learner = Learner(config.get("database_path", "data/learning.db"))
        self.files = FileManager(config.get("default_root", "~"))
        logging.basicConfig(
            filename=config.get("log_file", "assistant.log"),
            level=logging.INFO,
            format="%(asctime)s | %(levelname)s | %(message)s",
        )

    async def run(self) -> None:
        self.speaker.say(f"{self.name} est prête.")
        while True:
            try:
                heard = await asyncio.to_thread(self.listener.listen)
                text = heard.lower()
                print(f"Vous: {heard}")
                if self.config.get("activation_mode") == "wake_word" and self.wake_word not in text:
                    continue
                command = text.replace(self.wake_word, "", 1).strip()
                if command:
                    await self.handle(command)
            except sr.WaitTimeoutError:
                continue
            except sr.UnknownValueError:
                continue
            except KeyboardInterrupt:
                self.speaker.say("Arrêt de Celline.")
                break
            except Exception as exc:
                logging.exception("Erreur boucle principale")
                self.speaker.say(f"Erreur: {exc}")

    async def handle(self, command: str) -> None:
        normalized = self.learner.normalize_text(command)
        self.learner.learn_from_command(normalized)
        try:
            result = await self.execute(normalized)
            self.learner.record_success(result.pattern)
            logging.info("COMMAND=%s | OK | %s", command, result.message)
            self.speaker.say(result.message)
        except Exception as exc:
            pattern = self.detect_pattern(normalized)
            self.learner.record_failure(pattern, command, str(exc))
            logging.exception("COMMAND=%s | FAIL", command)
            self.speaker.say(f"Je n'ai pas réussi: {exc}")
            await self.propose_similar(command)

    async def execute(self, command: str) -> CommandResult:
        if command.startswith(("non ", "corrige", "correction")):
            self.learner.record_correction("", command)
            return CommandResult("correction", "Correction mémorisée.")

        if "crée" in command or "cree" in command or "créer" in command:
            name = self._extract_after(command, ["nommé", "nomme", "dossier"])
            location = self._extract_after(command, ["sur", "dans"], default=".")
            return CommandResult("create_folder", self.files.create_folder(name, self.learner.resolve_path_alias(location)))

        if "copie toutes les images" in command:
            src = self._between(command, "de", "dans")
            dst = self._extract_after(command, ["dans"])
            return CommandResult("copy_by_type", self.files.copy_by_type(src, dst, "images"))

        if "déplace" in command or "deplace" in command:
            src = self._between(command, "fichier", "dans") or self._between(command, "dossier", "dans")
            dst = self._extract_after(command, ["dans"])
            return CommandResult("move", self.files.move(src, self.learner.resolve_path_alias(dst)))

        if "copie" in command:
            src = self._between(command, "fichier", "dans") or self._between(command, "dossier", "dans")
            dst = self._extract_after(command, ["dans"])
            return CommandResult("copy", self.files.copy(src, self.learner.resolve_path_alias(dst)))

        if "renomme" in command:
            src = self._between(command, "renomme", "en")
            dst = self._extract_after(command, ["en"])
            return CommandResult("rename", self.files.rename(src, dst))

        if "supprime" in command or "efface" in command:
            permanent = "définitive" in command or "definitive" in command
            target = self._extract_after(command, ["fichier", "dossier", "supprime", "efface"])
            if not await self.confirm(f"Confirme-tu la suppression de {target} ?"):
                return CommandResult("delete_cancelled", "Suppression annulée.")
            return CommandResult("delete", self.files.delete(target, permanent))

        if "recherche" in command or "cherche" in command:
            pattern = self._between(command, "fichiers", "dans") or self._extract_after(command, ["fichier", "fichiers"])
            location = self._extract_after(command, ["dans"], default=".")
            matches = self.files.search(pattern, self.learner.resolve_path_alias(location))
            names = ", ".join(p.name for p in matches[:8]) or "aucun résultat"
            return CommandResult("search", f"{len(matches)} résultat(s): {names}")

        if "ouvre" in command:
            target = self._extract_after(command, ["fichier", "ouvre"])
            return CommandResult("open", self.files.open_file(target))

        if "lis" in command or "lire" in command:
            target = self._extract_after(command, ["fichier", "contenu", "lis"])
            content = self.files.read_text(target)
            return CommandResult("read", content or "Le fichier est vide.")

        if "écris" in command or "ecris" in command:
            target = self._between(command, "dans", ":")
            content = command.split(":", 1)[-1] if ":" in command else ""
            return CommandResult("write", self.files.write_text(target, content))

        if "organise" in command or "range" in command:
            folder = self._extract_after(command, ["dossier"])
            if not await self.confirm(f"Confirme-tu l'organisation de {folder} par type ?"):
                return CommandResult("organize_cancelled", "Organisation annulée.")
            return CommandResult("organize", self.files.organize_by_type(folder))

        if "apprends" in command and "comme" in command:
            alias, path = command.split("comme", 1)
            self.learner.remember_path(alias.replace("apprends", "").strip(), path.strip())
            return CommandResult("learn_path", "Chemin préféré mémorisé.")

        raise ValueError("Commande non reconnue.")

    async def confirm(self, question: str) -> bool:
        self.speaker.say(question)
        try:
            answer = (await asyncio.to_thread(self.listener.listen)).lower()
            return any(word in answer for word in ["oui", "confirme", "vas-y", "d'accord"])
        except Exception:
            return False

    async def propose_similar(self, command: str) -> None:
        words = [w for w in re.findall(r"[\w.-]+", command) if "." in w or len(w) > 4]
        if not words:
            return
        candidates = [p for p in Path.home().rglob("*") if p.is_file()][:2000]
        suggestions = self.learner.suggest_similar(words[-1], candidates)
        if suggestions:
            self.speaker.say("Fichiers similaires trouvés: " + ", ".join(p.name for p in suggestions))

    def detect_pattern(self, command: str) -> str:
        for key in ["crée", "copie", "déplace", "renomme", "supprime", "recherche", "ouvre", "lis", "organise"]:
            if key in command:
                return key
        return "unknown"

    def _extract_after(self, text: str, markers: list[str], default: str = "") -> str:
        for marker in markers:
            if marker in text:
                value = text.split(marker, 1)[1]
                value = re.split(r"\b(sur|dans|avec|par type)\b", value)[0] if marker not in ["sur", "dans", "en"] else value
                return value.strip(' ."\'')
        return default

    def _between(self, text: str, start: str, end: str) -> str:
        if start in text and end in text:
            return text.split(start, 1)[1].split(end, 1)[0].strip(' ."\'')
        return ""
