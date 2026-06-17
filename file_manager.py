from __future__ import annotations

import logging
import os
import platform
import re
import shutil
import subprocess
from collections import Counter
from datetime import datetime
from pathlib import Path

from send2trash import send2trash
from system_info import SystemInfo

logger = logging.getLogger(__name__)


class FileManager:
    def __init__(self, learner, default_root: str = "~", confirm_deletion: bool = True, confirm_bulk_ops: bool = True) -> None:
        self.learner = learner
        self.default_root = Path(default_root).expanduser()
        self.confirm_deletion = confirm_deletion
        self.confirm_bulk_ops = confirm_bulk_ops
        self.system_info = SystemInfo()

    def execute_command(self, command: str):
        command = self.learner.improve_command(command.lower().strip())
        logger.info("Commande: %s", command)

        for parser in (
            self._learn_from_command,
            self._parse_guide,
            self._parse_memory,
            self._parse_general,
            self._parse_system_info,
            self._parse_create,
            self._parse_move,
            self._parse_copy,
            self._parse_rename,
            self._parse_delete,
            self._parse_search,
            self._parse_open,
            self._parse_list_folder,
            self._parse_analyze_folder,
            self._parse_read,
            self._parse_write,
            self._parse_organize,
        ):
            result = parser(command)
            if result:
                return result
        return False, "Commande non reconnue."

    def execute_plan(self, plan):
        action = getattr(plan, "action", "")
        params = getattr(plan, "params", {}) or {}
        logger.info("Plan IA: %s %s", action, params)
        try:
            if action == "create_folder":
                return self.create_folder(self.resolve_path(str(params.get("path", ""))))
            if action == "create_file":
                return self.create_file(self.resolve_path(str(params.get("path", ""))))
            if action == "move":
                return self.move_item(str(params.get("source", "")), str(params.get("destination", "")))
            if action == "copy":
                return self.copy_item(str(params.get("source", "")), str(params.get("destination", "")))
            if action == "rename":
                return self.rename_item(str(params.get("source", "")), str(params.get("new_name", "")))
            if action == "delete":
                return self.delete_item(str(params.get("target", "")), bool(params.get("permanent", False)))
            if action == "search":
                return self.search_files(str(params.get("pattern", "")), str(params.get("location", "~")))
            if action == "open":
                return self.open_item(str(params.get("target", "")))
            if action == "read":
                return self.read_file(str(params.get("target", "")))
            if action == "write":
                return self.write_file(str(params.get("target", "")), str(params.get("content", "")))
            if action == "organize":
                return self.organize_by_type(str(params.get("folder", "")))
            if action == "list_folder":
                return self.list_folder(str(params.get("folder", "~")))
            if action == "analyze_folder":
                return self.analyze_folder(str(params.get("folder", "~")))
            if action == "memory_summary":
                return True, self.learner.memory_summary()
            if action == "list_aliases":
                aliases = self.learner.get_aliases()
                return True, "Alias : " + (" ; ".join(f"{a} -> {t}" for a, t in aliases.items()) if aliases else "aucun alias enregistré.")
            if action == "list_paths":
                paths = self.learner.get_preferred_paths()
                return True, "Chemins préférés : " + (" ; ".join(f"{a} -> {p}" for a, p in paths.items()) if paths else "aucun chemin enregistré.")
            if action == "stats":
                return True, self.learner.stats_summary()
            if action == "system_info":
                return True, self._system_topic(str(params.get("topic", "summary")))
            if action == "time":
                return True, f"Il est {datetime.now():%H:%M}."
            if action == "thanks":
                return True, "Je vous en prie."
            if action == "exit":
                return "exit", "Au revoir."
        except Exception as exc:
            logger.error("Plan IA refusé: %s", exc, exc_info=True)
            return False, str(exc)
        return False, "Action IA non autorisée."

    def _parse_guide(self, command: str):
        if command in {"aide", "help", "guide", "commandes", "liste commandes"}:
            return True, self.command_guide()
        return None

    def _parse_general(self, command: str):
        if re.search(r"\b(arrête-toi|arrête toi|stop|quitte|ferme-toi|au revoir)\b", command):
            return "exit", "Au revoir."
        if "heure" in command:
            return True, f"Il est {datetime.now():%H:%M}."
        if "merci" in command:
            return True, "Je vous en prie."
        if "comment ça va" in command or "ça va" in command:
            return True, "Je vais bien, prête à gérer vos fichiers."
        return None

    def _parse_memory(self, command: str):
        if re.search(r"\b(mémoire|memoire)\b", command) and re.search(r"\b(affiche|montre|résumé|resume|état|etat|liste)\b", command):
            return True, self.learner.memory_summary()
        if re.search(r"\b(alias|synonymes)\b", command) and re.search(r"\b(affiche|montre|liste|quels)\b", command):
            aliases = self.learner.get_aliases()
            return True, "Alias : " + (" ; ".join(f"{a} -> {t}" for a, t in aliases.items()) if aliases else "aucun alias enregistré.")
        if re.search(r"\b(chemins|raccourcis|dossiers favoris)\b", command) and re.search(r"\b(affiche|montre|liste|quels)\b", command):
            paths = self.learner.get_preferred_paths()
            return True, "Chemins préférés : " + (" ; ".join(f"{a} -> {p}" for a, p in paths.items()) if paths else "aucun chemin enregistré.")
        if re.search(r"\b(stats|statistiques|fréquentes|frequentes)\b", command):
            return True, self.learner.stats_summary()
        m = re.search(r"\b(?:oublie|supprime)\s+(?:l'|le\s+)?alias\s+(.+)", command)
        if m:
            alias = self._clean_name(m.group(1))
            ok = self.learner.remove_alias(alias)
            return True, f"Alias {alias} oublié." if ok else f"Aucun alias nommé {alias}."
        m = re.search(r"\b(?:oublie|supprime)\s+(?:le\s+)?chemin\s+(.+)", command)
        if m:
            alias = self._clean_name(m.group(1))
            ok = self.learner.remove_preferred_path(alias)
            return True, f"Chemin {alias} oublié." if ok else f"Aucun chemin nommé {alias}."
        return None

    def _learn_from_command(self, command: str):
        m = re.search(r"(?:apprends|mémorise|memorise)\s+(?:que\s+)?(.+?)\s+(?:veut dire|signifie|égal|egale?)\s+(.+)", command)
        if m:
            self.learner.add_alias(m.group(1), m.group(2))
            return True, f"Alias mémorisé : {m.group(1)} devient {m.group(2)}."
        m = re.search(r"(?:mémorise|memorise|enregistre)\s+(?:le\s+)?chemin\s+(.+?)\s+(?:comme|pour)\s+(.+)", command)
        if m:
            path, alias = self.resolve_path(m.group(1)), m.group(2)
            self.learner.add_preferred_path(alias, str(path))
            return True, f"Chemin préféré mémorisé : {alias}."
        return None

    def _parse_system_info(self, command: str):
        if not re.search(r"\b(pc|ordinateur|système|systeme|machine|disque|mémoire|memoire|ram|processeur|cpu|batterie|réseau|reseau|ip)\b", command):
            return None
        if re.search(r"\b(disque|stockage|espace)\b", command):
            return True, self.system_info.disk()
        if re.search(r"\b(mémoire|memoire|ram)\b", command):
            return True, self.system_info.memory()
        if re.search(r"\b(processeur|cpu)\b", command):
            return True, self.system_info.cpu()
        if "batterie" in command:
            return True, self.system_info.battery()
        if re.search(r"\b(réseau|reseau|ip|internet)\b", command):
            return True, self.system_info.network()
        if re.search(r"\b(système|systeme|windows|linux|mac)\b", command):
            return True, self.system_info.os_info()
        return True, self.system_info.summary()

    def _parse_create(self, command: str):
        if not re.search(r"\b(crée|creer|créer|créez|nouveau|nouvelle)\b", command):
            return None
        m = re.search(r"(?:dossier|répertoire|repertoire)\s+(?:nommé\s+|nomme\s+|appelé\s+|appele\s+|un\s+|une\s+|le\s+|la\s+)?(.+?)\s+(?:sur|dans|à|a)\s+(.+)", command)
        if m:
            return self.create_folder(self.resolve_path(m.group(2)) / self._clean_name(m.group(1)))
        m = re.search(r"(?:fichier|document)\s+(?:nommé\s+|nomme\s+|appelé\s+|appele\s+|un\s+|une\s+|le\s+|la\s+)?(.+?)\s+(?:sur|dans|à|a)\s+(.+)", command)
        if m:
            return self.create_file(self.resolve_path(m.group(2)) / self._clean_name(m.group(1)))
        return None

    def _parse_move(self, command: str):
        m = re.search(r"\b(?:déplace|deplace|déplacer|deplacer|bouge|mets)\s+(?:le\s+|la\s+|fichier\s+|dossier\s+)?(.+?)\s+(?:dans|vers|sur)\s+(.+)", command)
        return self.move_item(m.group(1), m.group(2)) if m else None

    def _parse_copy(self, command: str):
        m = re.search(r"\b(?:copie|copier|duplique)\s+(?:le\s+|la\s+|fichier\s+|dossier\s+)?(.+?)\s+(?:dans|vers|sur)\s+(.+)", command)
        return self.copy_item(m.group(1), m.group(2)) if m else None

    def _parse_rename(self, command: str):
        m = re.search(r"\b(?:renomme|renommer|change le nom de)\s+(?:le\s+|la\s+|fichier\s+|dossier\s+)?(.+?)\s+(?:en|par)\s+(.+)", command)
        return self.rename_item(m.group(1), m.group(2)) if m else None

    def _parse_delete(self, command: str):
        m = re.search(r"\b(?:supprime|supprimer|efface|enlève|enleve)\s+(définitivement\s+|definitivement\s+)?(?:le\s+|la\s+|fichier\s+|dossier\s+)?(.+)", command)
        return self.delete_item(m.group(2), bool(m.group(1))) if m else None

    def _parse_search(self, command: str):
        m = re.search(r"\b(?:recherche|cherche|trouve)\s+(?:tous\s+les\s+)?(?:fichiers\s+)?(.+?)\s+(?:dans|sur|sous)\s+(.+)", command)
        return self.search_files(m.group(1), m.group(2)) if m else None

    def _parse_open(self, command: str):
        m = re.search(r"\b(?:ouvre|ouvrir|lance)\s+(?:le\s+|la\s+|fichier\s+|dossier\s+)?(.+?)(?:\s+avec\s+(.+))?$", command)
        return self.open_item(m.group(1), m.group(2) if m and m.group(2) else None) if m else None

    def _parse_list_folder(self, command: str):
        m = re.search(r"\b(?:liste|affiche|montre)\s+(?:les\s+)?(?:fichiers\s+|dossiers\s+|contenu\s+)?(?:du\s+dossier\s+|le\s+dossier\s+|dossier\s+|dans\s+)?(.+)", command)
        if m and ("fichier" in command or "dossier" in command or "contenu" in command or command.startswith("liste")):
            return self.list_folder(m.group(1))
        return None

    def _parse_analyze_folder(self, command: str):
        m = re.search(r"\b(?:analyse|inspecte|résume|resume)\s+(?:le\s+)?(?:dossier\s+)?(.+)", command)
        return self.analyze_folder(m.group(1)) if m and "dossier" in command else None

    def _parse_read(self, command: str):
        m = re.search(r"\b(?:lis|affiche)\s+(?:le\s+contenu\s+de\s+|le\s+contenu\s+du\s+|le\s+|la\s+|fichier\s+)?(.+)", command)
        return self.read_file(m.group(1)) if m and ("contenu" in command or command.startswith("lis")) else None

    def _parse_write(self, command: str):
        m = re.search(r"\b(?:écris|ecris|ajoute)\s+(.+?)\s+(?:dans|au fichier)\s+(.+)", command)
        return self.write_file(m.group(2), m.group(1)) if m else None

    def _parse_organize(self, command: str):
        m = re.search(r"\b(?:organise|range|classe)\s+(?:le\s+|la\s+)?(?:dossier\s+)?(.+?)\s+par\s+type", command)
        return self.organize_by_type(m.group(1)) if m else None

    def resolve_path(self, text: str, base: Path | None = None) -> Path:
        text = self._clean_name(text)
        for alias, target in sorted(self.learner.get_preferred_paths().items(), key=lambda item: len(item[0]), reverse=True):
            if re.search(rf"\b{re.escape(alias)}\b", text):
                text = re.sub(rf"\b{re.escape(alias)}\b", lambda _m, value=target: value, text, count=1)
                break
        shortcuts = {
            "mon bureau": Path.home() / "Desktop",
            "le bureau": Path.home() / "Desktop",
            "bureau": Path.home() / "Desktop",
            "mes documents": Path.home() / "Documents",
            "documents": Path.home() / "Documents",
            "mes téléchargements": Path.home() / "Downloads",
            "mes telechargements": Path.home() / "Downloads",
            "téléchargements": Path.home() / "Downloads",
            "telechargements": Path.home() / "Downloads",
            "mes images": Path.home() / "Pictures",
            "images": Path.home() / "Pictures",
            "mes vidéos": Path.home() / "Videos",
            "mes videos": Path.home() / "Videos",
            "vidéos": Path.home() / "Videos",
            "videos": Path.home() / "Videos",
        }
        for label, path in sorted(shortcuts.items(), key=lambda item: len(item[0]), reverse=True):
            text = re.sub(rf"\b{re.escape(label)}\b", lambda _m, value=str(path): value, text, count=1)
        path = Path(text).expanduser()
        return (path if path.is_absolute() else (base or self.default_root) / path).resolve()

    def _clean_name(self, text: str) -> str:
        return re.sub(r"\s+", " ", text.strip().strip("\"'.,;:"))

    def _ensure_parent(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)

    def command_guide(self) -> str:
        return (
            "Commandes principales :\n"
            "- crée un dossier Factures dans documents\n"
            "- crée un fichier notes.txt dans documents\n"
            "- liste le dossier téléchargements\n"
            "- analyse le dossier documents\n"
            "- recherche rapport dans documents\n"
            "- déplace rapport.pdf dans mes documents\n"
            "- copie image.png dans mes images\n"
            "- renomme notes.txt en archive.txt\n"
            "- supprime archive.txt puis tape oui/non\n"
            "- organise le dossier téléchargements par type\n"
            "- mémorise le chemin C:\\Work comme mon boulot\n"
            "- apprends que range veut dire organise\n"
            "- affiche ma mémoire / liste alias / liste chemins / statistiques\n"
            "- donne les infos de mon ordinateur / mémoire / disque / cpu / ip / batterie"
        )

    def create_folder(self, path: Path):
        try:
            path.mkdir(parents=True, exist_ok=False)
            return True, f"Dossier {path.name} créé dans {path.parent}."
        except FileExistsError:
            return False, f"Le dossier {path.name} existe déjà."
        except Exception as exc:
            logger.error("Création dossier impossible: %s", exc, exc_info=True)
            return False, str(exc)

    def create_file(self, path: Path):
        try:
            self._ensure_parent(path)
            path.touch(exist_ok=False)
            return True, f"Fichier {path.name} créé dans {path.parent}."
        except FileExistsError:
            return False, f"Le fichier {path.name} existe déjà."
        except Exception as exc:
            logger.error("Création fichier impossible: %s", exc, exc_info=True)
            return False, str(exc)

    def move_item(self, src_text: str, dest_text: str):
        src, dest = self.resolve_path(src_text), self.resolve_path(dest_text)
        if dest.exists() and dest.is_dir():
            dest = dest / src.name
        try:
            self._ensure_parent(dest)
            shutil.move(str(src), str(dest))
            return True, f"{src.name} déplacé vers {dest.parent}."
        except Exception as exc:
            logger.error("Déplacement impossible: %s", exc, exc_info=True)
            return False, str(exc)

    def copy_item(self, src_text: str, dest_text: str):
        src, dest = self.resolve_path(src_text), self.resolve_path(dest_text)
        if dest.exists() and dest.is_dir():
            dest = dest / src.name
        try:
            self._ensure_parent(dest)
            shutil.copytree(src, dest, dirs_exist_ok=False) if src.is_dir() else shutil.copy2(src, dest)
            return True, f"{src.name} copié vers {dest.parent}."
        except Exception as exc:
            logger.error("Copie impossible: %s", exc, exc_info=True)
            return False, str(exc)

    def rename_item(self, old_text: str, new_text: str):
        old = self.resolve_path(old_text)
        new = old.parent / self._clean_name(new_text)
        try:
            old.rename(new)
            return True, f"{old.name} renommé en {new.name}."
        except Exception as exc:
            logger.error("Renommage impossible: %s", exc, exc_info=True)
            return False, str(exc)

    def delete_item(self, target_text: str, permanent: bool = False):
        target = self.resolve_path(target_text)
        if self.confirm_deletion:
            return "confirm", f"Confirmez-vous la suppression de {target.name} ?"
        try:
            if permanent:
                shutil.rmtree(target) if target.is_dir() else target.unlink()
            else:
                send2trash(str(target))
            return True, f"{target.name} {'supprimé définitivement' if permanent else 'envoyé à la corbeille'}."
        except Exception as exc:
            logger.error("Suppression impossible: %s", exc, exc_info=True)
            return False, str(exc)

    def search_files(self, pattern: str, location_text: str):
        location, pattern = self.resolve_path(location_text), self._clean_name(pattern)
        try:
            results = [p for p in location.rglob(f"*{pattern}*")][:10]
            if not results:
                return False, f"Aucun résultat dans {location}."
            return True, f"{len(results)} résultat(s) : " + " ; ".join(str(p) for p in results[:5])
        except Exception as exc:
            logger.error("Recherche impossible: %s", exc, exc_info=True)
            return False, str(exc)

    def open_item(self, target_text: str, app: str | None = None):
        target = self.resolve_path(target_text)
        if not target.exists():
            return False, f"{target.name} est introuvable."
        try:
            if app:
                subprocess.Popen([app, str(target)])
            elif platform.system() == "Windows":
                os.startfile(str(target))  # type: ignore[attr-defined]
            elif platform.system() == "Darwin":
                subprocess.Popen(["open", str(target)])
            else:
                subprocess.Popen(["xdg-open", str(target)])
            return True, f"Ouverture de {target.name}."
        except Exception as exc:
            logger.error("Ouverture impossible: %s", exc, exc_info=True)
            return False, str(exc)

    def list_folder(self, folder_text: str):
        folder = self.resolve_path(folder_text)
        if not folder.is_dir():
            return False, f"{folder.name} est introuvable."
        items = sorted(folder.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))[:30]
        if not items:
            return True, f"{folder} est vide."
        lines = [f"{'[D]' if p.is_dir() else '[F]'} {p.name}" for p in items]
        return True, f"Contenu de {folder} :\n" + "\n".join(lines)

    def analyze_folder(self, folder_text: str):
        folder = self.resolve_path(folder_text)
        if not folder.is_dir():
            return False, f"{folder.name} est introuvable."
        files = [p for p in folder.rglob("*") if p.is_file()]
        dirs = [p for p in folder.rglob("*") if p.is_dir()]
        total_size = sum(p.stat().st_size for p in files if p.exists())
        extensions = Counter(p.suffix.lower() or "sans extension" for p in files)
        top = ", ".join(f"{ext}: {count}" for ext, count in extensions.most_common(6)) or "aucun fichier"
        return True, (
            f"Analyse de {folder} : {len(files)} fichier(s), {len(dirs)} dossier(s), "
            f"{round(total_size / (1024 * 1024), 1)} Mo. Types principaux : {top}."
        )

    def read_file(self, target_text: str):
        target = self.resolve_path(target_text)
        if not target.is_file():
            return False, f"{target.name} est introuvable."
        try:
            return True, "Contenu : " + target.read_text(encoding="utf-8", errors="replace")[:1200]
        except Exception as exc:
            logger.error("Lecture impossible: %s", exc, exc_info=True)
            return False, str(exc)

    def write_file(self, target_text: str, content: str):
        target = self.resolve_path(target_text)
        try:
            self._ensure_parent(target)
            with target.open("a", encoding="utf-8") as file:
                file.write(content.strip() + "\n")
            return True, f"Texte ajouté dans {target.name}."
        except Exception as exc:
            logger.error("Écriture impossible: %s", exc, exc_info=True)
            return False, str(exc)

    def organize_by_type(self, folder_text: str):
        folder = self.resolve_path(folder_text)
        if not folder.is_dir():
            return False, f"{folder.name} est introuvable."
        categories = {
            "Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"},
            "Documents": {".pdf", ".doc", ".docx", ".txt", ".md", ".odt", ".xls", ".xlsx", ".ppt", ".pptx"},
            "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
            "Audio": {".mp3", ".wav", ".flac", ".m4a"},
            "Videos": {".mp4", ".avi", ".mkv", ".mov"},
        }
        moved = 0
        try:
            for item in list(folder.iterdir()):
                if not item.is_file():
                    continue
                category = next((name for name, exts in categories.items() if item.suffix.lower() in exts), "Autres")
                dest = folder / category
                dest.mkdir(exist_ok=True)
                shutil.move(str(item), str(dest / item.name))
                moved += 1
            return True, f"Organisation terminée : {moved} fichier(s) classé(s)."
        except Exception as exc:
            logger.error("Organisation impossible: %s", exc, exc_info=True)
            return False, str(exc)
