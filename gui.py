from __future__ import annotations

import queue
from datetime import datetime

import customtkinter as ctk

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

COLORS = {
    "bg": "#0b0910",
    "panel": "#17131f",
    "panel_2": "#211a2d",
    "primary": "#7c5cff",
    "primary_hover": "#5d43d6",
    "accent": "#22d3ee",
    "danger": "#ff4d6d",
    "text": "#f8f5ff",
    "muted": "#b5a8cc",
}


GUIDE_COMMANDS = [
    ("Aide", "aide"),
    ("Infos PC", "donne les infos de mon ordinateur"),
    ("Disque", "quel est l'espace disque libre"),
    ("Mémoire", "affiche ma mémoire"),
    ("Alias", "liste alias"),
    ("Chemins", "liste chemins préférés"),
    ("Lister", "liste le dossier téléchargements"),
    ("Analyser", "analyse le dossier documents"),
    ("Créer dossier", "crée un dossier TestCelline dans documents"),
    ("Créer fichier", "crée un fichier notes.txt dans documents"),
    ("Rechercher", "recherche rapport dans documents"),
    ("Organiser", "organise le dossier téléchargements par type"),
    ("Apprendre alias", "apprends que range veut dire organise"),
    ("Mémoriser chemin", "mémorise le chemin C:\\Work comme mon boulot"),
]


class AssistantGUI:
    def __init__(self, controller) -> None:
        self.controller = controller
        self.controller.set_gui(self)
        self.queue = queue.Queue()

        self.root = ctk.CTk()
        self.root.title("Celline - Gestionnaire intelligent")
        self.root.geometry("1120x720")
        self.root.minsize(860, 560)
        self.root.configure(fg_color=COLORS["bg"])
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.grid_columnconfigure(0, weight=0)
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(1, weight=1)

        self._build_header()
        self._build_guide()
        self._build_chat()
        self._build_command_bar()
        self.add_message("assistant", "Mode clavier activé. Tapez une commande ou cliquez sur un exemple à gauche.")

    def run(self) -> None:
        self.controller.start()
        self.command_entry.focus_set()
        self._tick()
        self.root.mainloop()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self.root, fg_color=COLORS["panel"], corner_radius=0, height=72)
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(0, weight=1)

        title = ctk.CTkFrame(header, fg_color="transparent")
        title.grid(row=0, column=0, sticky="w", padx=24, pady=12)
        ctk.CTkLabel(title, text="Celline", font=ctk.CTkFont(size=25, weight="bold"), text_color=COLORS["text"]).pack(anchor="w")
        self.status_label = ctk.CTkLabel(title, text="Gestionnaire clavier", font=ctk.CTkFont(size=13), text_color=COLORS["muted"])
        self.status_label.pack(anchor="w")

        self.time_label = ctk.CTkLabel(header, text="", font=ctk.CTkFont(size=16), text_color=COLORS["accent"])
        self.time_label.grid(row=0, column=1, sticky="e", padx=24)

    def _build_guide(self) -> None:
        guide_panel = ctk.CTkFrame(self.root, fg_color=COLORS["panel"], width=300, corner_radius=0)
        guide_panel.grid(row=1, column=0, sticky="nsw")
        guide_panel.grid_propagate(False)
        guide_panel.grid_rowconfigure(0, weight=1)
        guide_panel.grid_columnconfigure(0, weight=1)

        self.guide = ctk.CTkScrollableFrame(guide_panel, fg_color=COLORS["panel"], corner_radius=0)
        self.guide.grid(row=0, column=0, sticky="nsew")
        ctk.CTkLabel(self.guide, text="Guide commandes", font=ctk.CTkFont(size=18, weight="bold"), text_color=COLORS["text"]).pack(anchor="w", padx=18, pady=(18, 8))
        ctk.CTkLabel(
            self.guide,
            text="Cliquez pour remplir la commande, puis Entrée.",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["muted"],
            wraplength=250,
            justify="left",
        ).pack(anchor="w", padx=18, pady=(0, 14))

        for label, command in GUIDE_COMMANDS:
            ctk.CTkButton(
                self.guide,
                text=label,
                height=34,
                corner_radius=8,
                anchor="w",
                fg_color=COLORS["panel_2"],
                hover_color=COLORS["primary_hover"],
                command=lambda value=command: self.fill_command(value),
            ).pack(fill="x", padx=14, pady=4)

    def _build_chat(self) -> None:
        self.chat = ctk.CTkScrollableFrame(self.root, fg_color=COLORS["bg"], corner_radius=0)
        self.chat.grid(row=1, column=1, sticky="nsew", padx=14, pady=14)
        self.chat.grid_columnconfigure(0, weight=1)

    def _build_command_bar(self) -> None:
        bar = ctk.CTkFrame(self.root, fg_color=COLORS["panel"], corner_radius=0, height=92)
        bar.grid(row=2, column=0, columnspan=2, sticky="ew")
        bar.grid_propagate(False)
        bar.grid_columnconfigure(0, weight=1)

        self.command_entry = ctk.CTkEntry(
            bar,
            height=50,
            placeholder_text="Tapez une commande : aide, liste le dossier documents, analyse le dossier téléchargements...",
            fg_color=COLORS["panel_2"],
            border_color=COLORS["primary"],
            font=ctk.CTkFont(size=15),
        )
        self.command_entry.grid(row=0, column=0, sticky="ew", padx=(24, 12), pady=21)
        self.command_entry.bind("<Return>", lambda _event: self.submit_text_command())
        self.command_entry.bind("<Control-l>", lambda _event: self.clear_chat())

        self.send_button = ctk.CTkButton(
            bar,
            text="Envoyer",
            width=110,
            height=50,
            corner_radius=8,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=self.submit_text_command,
        )
        self.send_button.grid(row=0, column=1, padx=(0, 24), pady=21)

    def add_message(self, sender: str, text: str) -> None:
        is_user = sender == "user"
        bubble = ctk.CTkFrame(
            self.chat,
            fg_color=COLORS["primary"] if is_user else COLORS["panel_2"],
            corner_radius=8,
        )
        bubble.grid(sticky="e" if is_user else "w", padx=18, pady=6)
        ctk.CTkLabel(
            bubble,
            text=text,
            wraplength=690,
            justify="right" if is_user else "left",
            text_color=COLORS["text"],
            font=ctk.CTkFont(size=14),
        ).pack(padx=14, pady=10)
        self.root.after(20, lambda: self.chat._parent_canvas.yview_moveto(1.0))

    def fill_command(self, command: str) -> None:
        self.command_entry.delete(0, "end")
        self.command_entry.insert(0, command)
        self.command_entry.focus_set()

    def submit_text_command(self) -> None:
        command = self.command_entry.get().strip()
        if command:
            self.command_entry.delete(0, "end")
            self.controller.submit_text_command(command)

    def clear_chat(self) -> None:
        for child in self.chat.winfo_children():
            child.destroy()

    def send_message(self, sender: str, text: str) -> None:
        self.queue.put(("message", sender, text))

    def set_status(self, status: str, color: str | None = None) -> None:
        self.queue.put(("status", status, color))

    def _tick(self) -> None:
        self.time_label.configure(text=datetime.now().strftime("%H:%M"))
        while True:
            try:
                kind, a, b = self.queue.get_nowait()
                self.add_message(a, b) if kind == "message" else self._apply_status(a, b)
            except queue.Empty:
                break
        self.root.after(100, self._tick)

    def _apply_status(self, status: str, color: str | None = None) -> None:
        labels = {
            "veille": ("Prêt", COLORS["muted"]),
            "écoute": ("Écoute", COLORS["accent"]),
            "réflexion": ("Analyse IA", COLORS["accent"]),
            "parle": ("Réponse", COLORS["primary"]),
            "erreur": ("Erreur", COLORS["danger"]),
            "pause": ("Pause", COLORS["danger"]),
        }
        text, default_color = labels.get(status, (status, COLORS["muted"]))
        self.status_label.configure(text=text, text_color=color or default_color)

    def _on_close(self) -> None:
        self.controller.stop()

    def close(self) -> None:
        if self.root.winfo_exists():
            self.root.after(0, self.root.destroy)
