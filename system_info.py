from __future__ import annotations

import getpass
import platform
import socket
import shutil
from pathlib import Path


class SystemInfo:
    def summary(self) -> str:
        return (
            f"Ordinateur {socket.gethostname()}, utilisateur {getpass.getuser()}, "
            f"système {platform.system()} {platform.release()}, Python {platform.python_version()}. "
            f"{self.memory()} {self.disk()}"
        )

    def os_info(self) -> str:
        return f"Système : {platform.system()} {platform.release()} ({platform.version()})."

    def network(self) -> str:
        try:
            ip = socket.gethostbyname(socket.gethostname())
        except OSError:
            ip = "indisponible"
        return f"Nom du PC : {socket.gethostname()}. Adresse IP locale : {ip}."

    def disk(self) -> str:
        total, used, free = shutil.disk_usage(Path.home().anchor or Path.home())
        return f"Disque : {self._gb(free)} Go libres sur {self._gb(total)} Go."

    def memory(self) -> str:
        try:
            import psutil

            mem = psutil.virtual_memory()
            return f"Mémoire : {self._gb(mem.available)} Go disponibles sur {self._gb(mem.total)} Go."
        except Exception:
            return "Mémoire : installez psutil pour obtenir le détail."

    def cpu(self) -> str:
        try:
            import psutil

            return f"Processeur : {platform.processor() or 'inconnu'}, utilisation {psutil.cpu_percent(interval=0.4)}%."
        except Exception:
            return f"Processeur : {platform.processor() or 'inconnu'}."

    def battery(self) -> str:
        try:
            import psutil

            battery = psutil.sensors_battery()
            if not battery:
                return "Aucune batterie détectée."
            state = "en charge" if battery.power_plugged else "sur batterie"
            return f"Batterie : {int(battery.percent)}%, {state}."
        except Exception:
            return "Batterie : information indisponible."

    def _gb(self, value: int | float) -> float:
        return round(value / (1024**3), 1)
