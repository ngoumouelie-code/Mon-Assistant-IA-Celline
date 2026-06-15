from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from send2trash import send2trash


class FileManager:
    IMAGE_EXT = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg"}
    DOC_EXT = {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".xls", ".xlsx", ".ppt", ".pptx"}
    ARCHIVE_EXT = {".zip", ".rar", ".7z", ".tar", ".gz"}

    def __init__(self, default_root: str = "~") -> None:
        self.default_root = Path(default_root).expanduser().resolve()

    def resolve(self, raw: str | Path) -> Path:
        text = str(raw).strip().strip('"').strip("'")
        shortcuts = {
            "bureau": Path.home() / "Desktop",
            "desktop": Path.home() / "Desktop",
            "documents": Path.home() / "Documents",
            "téléchargements": Path.home() / "Downloads",
            "telechargements": Path.home() / "Downloads",
            "downloads": Path.home() / "Downloads",
            "images": Path.home() / "Pictures",
        }
        base = shortcuts.get(text.lower(), Path(text).expanduser())
        if not base.is_absolute():
            base = self.default_root / base
        return base.resolve()

    def ensure_inside_root(self, path: Path) -> None:
        root = self.default_root
        if root != Path.home().resolve() and root not in path.resolve().parents and path.resolve() != root:
            raise PermissionError(f"Chemin hors racine autorisée: {path}")

    def create_folder(self, name: str, location: str = ".") -> str:
        target = self.resolve(location) / name.strip().strip('"')
        self.ensure_inside_root(target)
        target.mkdir(parents=True, exist_ok=True)
        return f"Dossier créé: {target}"

    def move(self, src: str, dst: str) -> str:
        source, target_dir = self.find_one(src), self.resolve(dst)
        self.ensure_inside_root(source)
        self.ensure_inside_root(target_dir)
        target_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(target_dir / source.name))
        return f"Déplacé vers {target_dir / source.name}"

    def copy(self, src: str, dst: str) -> str:
        source, target_dir = self.find_one(src), self.resolve(dst)
        self.ensure_inside_root(source)
        self.ensure_inside_root(target_dir)
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / source.name
        shutil.copytree(source, target, dirs_exist_ok=True) if source.is_dir() else shutil.copy2(source, target)
        return f"Copié vers {target}"

    def copy_by_type(self, src_dir: str, dst_dir: str, file_type: str) -> str:
        source, target = self.resolve(src_dir), self.resolve(dst_dir)
        self.ensure_inside_root(source)
        self.ensure_inside_root(target)
        target.mkdir(parents=True, exist_ok=True)
        exts = self._exts_for_type(file_type)
        count = 0
        for item in source.rglob("*"):
            if item.is_file() and item.suffix.lower() in exts:
                shutil.copy2(item, target / item.name)
                count += 1
        return f"{count} fichier(s) copié(s) vers {target}"

    def rename(self, src: str, new_name: str) -> str:
        source = self.find_one(src)
        target = source.with_name(new_name.strip().strip('"'))
        self.ensure_inside_root(source)
        source.rename(target)
        return f"Renommé en {target.name}"

    def delete(self, target: str, permanent: bool = False) -> str:
        path = self.find_one(target)
        self.ensure_inside_root(path)
        if permanent:
            shutil.rmtree(path) if path.is_dir() else path.unlink()
            return f"Suppression définitive effectuée: {path}"
        send2trash(str(path))
        return f"Envoyé à la corbeille: {path}"

    def search(self, pattern: str, location: str = ".") -> list[Path]:
        root = self.resolve(location)
        self.ensure_inside_root(root)
        needle = pattern.strip().strip('"').lower()
        return [p for p in root.rglob("*") if needle in p.name.lower()]

    def open_file(self, target: str) -> str:
        path = self.find_one(target)
        self.ensure_inside_root(path)
        if sys.platform.startswith("win"):
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
        return f"Ouverture de {path.name}"

    def read_text(self, target: str, max_chars: int = 2500) -> str:
        path = self.find_one(target)
        self.ensure_inside_root(path)
        return path.read_text(encoding="utf-8", errors="replace")[:max_chars]

    def write_text(self, target: str, content: str, append: bool = True) -> str:
        path = self.resolve(target)
        self.ensure_inside_root(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        mode = "a" if append else "w"
        with path.open(mode, encoding="utf-8") as file:
            file.write(content + "\n")
        return f"Texte écrit dans {path}"

    def organize_by_type(self, folder: str) -> str:
        root = self.resolve(folder)
        self.ensure_inside_root(root)
        buckets = {"images": self.IMAGE_EXT, "docs": self.DOC_EXT, "archives": self.ARCHIVE_EXT, "autres": set()}
        counts = {name: 0 for name in buckets}
        for item in list(root.iterdir()):
            if not item.is_file():
                continue
            bucket = next((name for name, exts in buckets.items() if item.suffix.lower() in exts), "autres")
            target_dir = root / bucket
            target_dir.mkdir(exist_ok=True)
            shutil.move(str(item), str(target_dir / item.name))
            counts[bucket] += 1
        return ", ".join(f"{k}: {v}" for k, v in counts.items())

    def find_one(self, name_or_path: str) -> Path:
        candidate = self.resolve(name_or_path)
        if candidate.exists():
            return candidate
        matches = self.search(name_or_path, str(self.default_root))
        if not matches:
            raise FileNotFoundError(f"Introuvable: {name_or_path}")
        return matches[0]

    def _exts_for_type(self, file_type: str) -> set[str]:
        text = file_type.lower()
        if "image" in text:
            return self.IMAGE_EXT
        if "archive" in text:
            return self.ARCHIVE_EXT
        if "doc" in text or "texte" in text:
            return self.DOC_EXT
        return set()
