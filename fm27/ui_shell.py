import tkinter as tk
from typing import Callable, Dict, Optional
from .theme import DARK_THEME, NAV_SECTIONS


class FM27MainWindow:
    """FM 2027 koyu temali ana pencere, sol menu ve ust bilgi cubugu."""

    def __init__(self, root: tk.Tk, club_name: str = "2026-2027 Kulup", season: str = "2026/27", week: int = 1):
        self.root = root
        self.root.title("Next Generation Football Manager 2027")
        self.root.geometry("1280x780")
        self.root.minsize(1024, 640)
        self.root.configure(bg=DARK_THEME["bg_main"])

        self.active_key = "overview"
        self.nav_buttons: Dict[str, tk.Button] = {}
        self.on_section_change: Optional[Callable[[str], None]] = None

        self._build_layout(club_name, season, week)
        self.select_section("overview")

    def _build_layout(self, club_name: str, season: str, week: int) -> None:
        # Ust bilgi cubugu
        topbar = tk.Frame(self.root, bg=DARK_THEME["bg_topbar"], height=56, highlightbackground=DARK_THEME["border"], highlightthickness=1)
        topbar.pack(side=tk.TOP, fill=tk.X)
        topbar.pack_propagate(False)

        tk.Label(
            topbar,
            text="FM 2027 STUDIO",
            bg=DARK_THEME["bg_topbar"],
            fg=DARK_THEME["accent_primary"],
            font=("Segoe UI", 13, "bold"),
        ).pack(side=tk.LEFT, padx=18)

        self.status_label = tk.Label(
            topbar,
            text=f"Kulup: {club_name}   |   Sezon: {season}   |   Hafta: {week}",
            bg=DARK_THEME["bg_topbar"],
            fg=DARK_THEME["text_primary"],
            font=("Segoe UI", 10),
        )
        self.status_label.pack(side=tk.LEFT, padx=12)

        # Ana govde: sol navigasyon + sag icerik alani
        body = tk.Frame(self.root, bg=DARK_THEME["bg_main"])
        body.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        sidebar = tk.Frame(body, bg=DARK_THEME["bg_sidebar"], width=230, highlightbackground=DARK_THEME["border"], highlightthickness=1)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)

        tk.Label(
            sidebar,
            text="MENAJER MERKEZI",
            bg=DARK_THEME["bg_sidebar"],
            fg=DARK_THEME["text_secondary"],
            font=("Segoe UI", 9, "bold"),
            anchor="w",
        ).pack(fill=tk.X, padx=14, pady=(16, 8))

        for key, title in NAV_SECTIONS:
            btn = tk.Button(
                sidebar,
                text=f"  {title}",
                bg=DARK_THEME["bg_sidebar"],
                fg=DARK_THEME["text_primary"],
                activebackground=DARK_THEME["bg_card_alt"],
                activeforeground=DARK_THEME["accent_primary"],
                relief=tk.FLAT,
                bd=0,
                anchor="w",
                font=("Segoe UI", 10),
                padx=12,
                pady=9,
                cursor="hand2",
                command=lambda k=key: self.select_section(k),
            )
            btn.pack(fill=tk.X, padx=8, pady=2)
            self.nav_buttons[key] = btn

        self.content_area = tk.Frame(body, bg=DARK_THEME["bg_main"])
        self.content_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=18, pady=18)

        self.panel_header = tk.Label(
            self.content_area,
            text="",
            bg=DARK_THEME["bg_main"],
            fg=DARK_THEME["text_primary"],
            font=("Segoe UI", 16, "bold"),
            anchor="w",
        )
        self.panel_header.pack(fill=tk.X, pady=(0, 12))

        self.panel_body = tk.Frame(self.content_area, bg=DARK_THEME["bg_card"], highlightbackground=DARK_THEME["border"], highlightthickness=1)
        self.panel_body.pack(fill=tk.BOTH, expand=True)

        self.panel_info = tk.Label(
            self.panel_body,
            text="",
            bg=DARK_THEME["bg_card"],
            fg=DARK_THEME["text_secondary"],
            font=("Segoe UI", 11),
            justify=tk.LEFT,
            anchor="nw",
            padx=20,
            pady=20,
        )
        self.panel_info.pack(fill=tk.BOTH, expand=True)

    def update_header(self, club_name: str, season: str, week: int) -> None:
        self.status_label.config(text=f"Kulup: {club_name}   |   Sezon: {season}   |   Hafta: {week}")

    def select_section(self, key: str) -> None:
        self.active_key = key
        for k, btn in self.nav_buttons.items():
            if k == key:
                btn.config(bg=DARK_THEME["bg_card_alt"], fg=DARK_THEME["accent_primary"])
            else:
                btn.config(bg=DARK_THEME["bg_sidebar"], fg=DARK_THEME["text_primary"])

        title_map = dict(NAV_SECTIONS)
        title = title_map.get(key, key)
        self.panel_header.config(text=title)
        self.panel_info.config(text=f"{title} modulu hazirlaniyor. Asama 4 ve devaminda aktif verilerle baglanacak.")

        if self.on_section_change:
            self.on_section_change(key)
