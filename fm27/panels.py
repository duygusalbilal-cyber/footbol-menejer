import tkinter as tk
from tkinter import messagebox
from typing import Optional
from .app_controller import FM27GameController
from .roadmap_system import RoadmapSystem
from .theme import DARK_THEME
from .training_engine import TRAINING_FOCUSES


class SectionPanelRenderer:
    """FM27MainWindow icindeki panel alanini aktif moduller ve yol haritasi islemleriyle doldurur."""

    def __init__(self, parent: tk.Frame, controller: FM27GameController, on_state_change=None, on_navigate=None):
        self.parent = parent
        self.controller = controller
        self.roadmap = RoadmapSystem(controller)
        self.on_state_change = on_state_change
        self.on_navigate = on_navigate
        self.canvas: Optional[tk.Canvas] = None

    def _clear(self) -> None:
        for child in self.parent.winfo_children():
            child.destroy()
        self.canvas = None

    def _notify(self) -> None:
        if callable(self.on_state_change):
            self.on_state_change()

    def _go(self, section_key: str) -> None:
        if callable(self.on_navigate):
            self.on_navigate(section_key)
        else:
            self.render(section_key)

    def render(self, section_key: str) -> None:
        self._clear()
        handlers = {
            "overview": self._render_overview,
            "squad": self._render_squad,
            "tactics": self._render_tactics,
            "match": self._render_match,
            "fixtures": self._render_fixtures,
            "transfers": self._render_transfers,
            "training": self._render_training,
            "news": self._render_news,
            "saves": self._render_saves,
        }
        handlers.get(section_key, self._render_overview)()

    def _make_button(self, parent: tk.Widget, text: str, command, accent: str = "accent_primary") -> tk.Button:
        return tk.Button(
            parent,
            text=text,
            bg=DARK_THEME[accent],
            fg=DARK_THEME["bg_main"],
            activebackground=DARK_THEME["accent_secondary"],
            activeforeground=DARK_THEME["bg_main"],
            relief=tk.FLAT,
            font=("Segoe UI", 9, "bold"),
            padx=11,
            pady=6,
            cursor="hand2",
            command=command,
        )

    def _render_overview(self) -> None:
        club = self.controller.user_club
        audit = self.roadmap.audit_repo_and_data(".")
        row = self.controller.league.standings.get(club.id)
        pos_str = f"{row.points} P ({row.won}G {row.drawn}B {row.lost}M)" if row else "0 P"
        summary = (
            f"Kulup: {club.name}  |  Bakiye: EUR {club.balance:,}  |  Transfer Butcesi: EUR {club.transfer_budget:,}\n"
            f"Yonetim Kredisi: %{club.board_confidence}  |  Taraftar Memnuniyeti: %{club.fan_satisfaction}\n"
            f"Lig Durumu: {pos_str}  |  Sezon: {self.controller.season}  |  Hafta: {self.controller.current_week}  |  Rakip: {self.controller.next_fixture_opponent().name}\n"
            f"Veri Durumu: {audit['club_count']} Kulup, {audit['player_count']} Oyuncu, {audit['free_agent_count']} Serbest Oyuncu"
        )
        tk.Label(
            self.parent,
            text=summary,
            bg=DARK_THEME["bg_card"],
            fg=DARK_THEME["text_primary"],
            font=("Segoe UI", 10),
            justify=tk.LEFT,
            anchor="nw",
            padx=16,
            pady=12,
        ).pack(fill=tk.X)

        bar = tk.Frame(self.parent, bg=DARK_THEME["bg_card"])
        bar.pack(fill=tk.X, padx=16, pady=(0, 10))
        self._make_button(bar, "Haftayi Simule Et", lambda: (self.controller.simulate_full_week(), self._notify(), self.render("overview"))).pack(side=tk.LEFT, padx=(0, 8))
        self._make_button(bar, "2D Mac Merkezine Git", lambda: self._go("match"), "accent_secondary").pack(side=tk.LEFT, padx=(0, 8))
        self._make_button(bar, "Yeni Sezona Gec", lambda: (self.roadmap.advance_new_season(), self._notify(), self.render("overview")), "accent_warning").pack(side=tk.LEFT)

        recent = "\n".join(f"- [{n.category.upper()}] {n.headline}" for n in self.controller.media.feed[:6]) or "Henuz yeni haber yok."
        tk.Label(
            self.parent,
            text=f"Son Gelismeler:\n{recent}",
            bg=DARK_THEME["bg_card_alt"],
            fg=DARK_THEME["text_secondary"],
            font=("Segoe UI", 10),
            justify=tk.LEFT,
            anchor="nw",
            padx=16,
            pady=12,
        ).pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 16))

    def _render_squad(self) -> None:
        mgr = self.controller.squad_manager
        top = tk.Frame(self.parent, bg=DARK_THEME["bg_card"])
        top.pack(fill=tk.X, padx=16, pady=10)
        self._make_button(top, "En Iyi 11'i Sec", lambda: (mgr.auto_pick_xi(self.controller.tactics.settings.get("formation", "4-2-3-1")), self.render("squad"))).pack(side=tk.LEFT, padx=(0, 8))
        self._make_button(top, "Kondisyon Yenile (+5)", lambda: (mgr.advance_recovery(days=1, condition_delta=5), self.render("squad")), "accent_secondary").pack(side=tk.LEFT, padx=(0, 8))

        def quick_sub() -> None:
            if mgr.starting_xi and mgr.bench:
                out_p = mgr.starting_xi[-1]
                in_p = next((b for b in mgr.bench if mgr.is_available(b.id)), mgr.bench[0])
                mgr.substitute_player(out_p.id, in_p.id)
                self.render("squad")

        self._make_button(top, "Hizli Degisiklik (Son 11 <-> Yedek)", quick_sub, "accent_warning").pack(side=tk.LEFT)

        lines = ["--- İLK 11 ---"]
        for idx, p in enumerate(mgr.starting_xi, start=1):
            lines.append(f"{idx:02d}. {p.name} ({p.position}) | OVR {p.ovr} | Kond %{mgr.get_condition(p.id)} | Sozl {p.contract_years}y | EUR {p.market_value:,}")
        lines.append("\n--- YEDEKLER ---")
        for p in mgr.bench[:10]:
            durum = "Musait" if mgr.is_available(p.id) else f"Sakat ({mgr.injury_days.get(p.id, 0)}g)"
            lines.append(f"- {p.name} ({p.position}) | OVR {p.ovr} | {durum}")

        tk.Label(
            self.parent,
            text="\n".join(lines),
            bg=DARK_THEME["bg_card_alt"],
            fg=DARK_THEME["text_primary"],
            font=("Consolas", 9),
            justify=tk.LEFT,
            anchor="nw",
            padx=16,
            pady=12,
        ).pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 16))

    def _render_tactics(self) -> None:
        tactics = self.controller.tactics
        row = tk.Frame(self.parent, bg=DARK_THEME["bg_card"])
        row.pack(fill=tk.X, padx=16, pady=10)

        for form in ["4-3-3", "4-2-3-1", "4-4-2", "3-5-2", "3-4-3"]:
            self._make_button(
                row,
                form,
                lambda f=form: (tactics.set_formation(f), self.controller.squad_manager.auto_pick_xi(f), self.render("tactics")),
                "accent_primary" if tactics.settings.get("formation") == form else "accent_secondary",
            ).pack(side=tk.LEFT, padx=(0, 6))

        m_row = tk.Frame(self.parent, bg=DARK_THEME["bg_card"])
        m_row.pack(fill=tk.X, padx=16, pady=(0, 10))
        for ment in ["Defansif", "Dengeli", "Hucumcu"]:
            self._make_button(
                m_row,
                f"Mentalite: {ment}",
                lambda m=ment: (tactics.set_instruction("mentality", m), self.render("tactics")),
                "accent_warning",
            ).pack(side=tk.LEFT, padx=(0, 6))

        mods = tactics.get_tactical_modifiers()
        info = (
            f"Aktif Dizilis: {tactics.settings.get('formation')}  |  Mentalite: {tactics.settings.get('mentality')}\n"
            f"Pres: {tactics.settings.get('pressing')}  |  Tempo: {tactics.settings.get('tempo')}  |  Pas: {tactics.settings.get('passing_style')}\n"
            f"Hucum Katsayisi: {mods['attack']}  |  Savunma Katsayisi: {mods['defense']}  |  Kondisyon Tuketimi: {mods['stamina_drain']}"
        )
        tk.Label(
            self.parent,
            text=info,
            bg=DARK_THEME["bg_card_alt"],
            fg=DARK_THEME["text_primary"],
            font=("Segoe UI", 11),
            justify=tk.LEFT,
            anchor="nw",
            padx=16,
            pady=14,
        ).pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 16))

    def _draw_pitch_2d(self) -> None:
        if not self.canvas:
            return
        self.canvas.delete("all")
        w = int(self.canvas.winfo_reqwidth())
        h = int(self.canvas.winfo_reqheight())
        self.canvas.create_rectangle(8, 8, w - 8, h - 8, outline="#38bdf8", width=2)
        self.canvas.create_line(w // 2, 8, w // 2, h - 8, fill="#38bdf8", width=1)
        self.canvas.create_oval(w // 2 - 42, h // 2 - 42, w // 2 + 42, h // 2 + 42, outline="#38bdf8", width=1)

        engine = self.controller.live_match
        if engine:
            for st in engine.home_states:
                if st.on_pitch:
                    px, py = int(st.x * (w - 30)) + 15, int(st.y * (h - 30)) + 15
                    self.canvas.create_oval(px - 7, py - 7, px + 7, py + 7, fill="#10b981", outline="#ffffff")
                    self.canvas.create_text(px, py - 11, text=st.player_name.split()[-1][:8], fill="#d1fae5", font=("Segoe UI", 7))
            for st in engine.away_states:
                if st.on_pitch:
                    px, py = int(st.x * (w - 30)) + 15, int(st.y * (h - 30)) + 15
                    self.canvas.create_oval(px - 7, py - 7, px + 7, py + 7, fill="#ef4444", outline="#ffffff")
                    self.canvas.create_text(px, py + 12, text=st.player_name.split()[-1][:8], fill="#fee2e2", font=("Segoe UI", 7))
            bx = int(engine.ball_pos[0] * (w - 30)) + 15
            by = int(engine.ball_pos[1] * (h - 30)) + 15
            self.canvas.create_oval(bx - 5, by - 5, bx + 5, by + 5, fill="#f59e0b", outline="#000000")

    def _render_match(self) -> None:
        ctrl = self.controller
        rep = ctrl.last_match_report or (ctrl.live_match.report if ctrl.live_match else None)
        minute = ctrl.live_match.minute if ctrl.live_match else (90 if rep else 0)
        score = f"{rep.home_goals} - {rep.away_goals}" if rep else "0 - 0"

        hdr = tk.Frame(self.parent, bg=DARK_THEME["bg_card"])
        hdr.pack(fill=tk.X, padx=16, pady=(10, 4))
        tk.Label(
            hdr,
            text=f"Dakika: {minute}'   |   Skor: {score}",
            bg=DARK_THEME["bg_card"],
            fg=DARK_THEME["accent_primary"],
            font=("Segoe UI", 11, "bold"),
        ).pack(side=tk.LEFT, padx=(0, 10))
        self._make_button(hdr, "+15 Dakika", lambda: (ctrl.start_or_step_match(15), self._notify(), self.render("match"))).pack(side=tk.LEFT, padx=(0, 6))
        self._make_button(hdr, "Hucumcu Müdahale", lambda: (self.roadmap.apply_live_match_intervention(mentality="Hucumcu", pressing="Yuksek Pres"), self.render("match")), "accent_warning").pack(side=tk.LEFT, padx=(0, 6))
        self._make_button(hdr, "Maci Bitir", lambda: (ctrl.simulate_full_week(), self._notify(), self.render("match")), "accent_secondary").pack(side=tk.LEFT)

        self.canvas = tk.Canvas(self.parent, bg="#0f291e", width=560, height=225, highlightthickness=1, highlightbackground=DARK_THEME["border"])
        self.canvas.pack(padx=16, pady=6)
        self._draw_pitch_2d()

        ev_lines = [ev.description for ev in (rep.events[-7:] if rep and rep.events else [])] or ["Mac baslatmak icin '+15 Dakika' veya 'Maci Bitir' tusuna bas."]
        tk.Label(
            self.parent,
            text="\n".join(ev_lines),
            bg=DARK_THEME["bg_card_alt"],
            fg=DARK_THEME["text_primary"],
            font=("Consolas", 9),
            justify=tk.LEFT,
            anchor="nw",
            padx=12,
            pady=8,
        ).pack(fill=tk.BOTH, expand=True, padx=16, pady=(4, 12))

    def _render_fixtures(self) -> None:
        table = self.controller.league.get_table()
        lines = ["SIRA | KULUP                    | O  | G  | B  | M  | AV  | P"]
        for idx, r in enumerate(table, start=1):
            lines.append(f"{idx:02d}   | {r.club_name:<24} | {r.played:02d} | {r.won:02d} | {r.drawn:02d} | {r.lost:02d} | {r.goal_diff:+03d} | {r.points:02d}")
        tk.Label(
            self.parent,
            text="\n".join(lines),
            bg=DARK_THEME["bg_card_alt"],
            fg=DARK_THEME["text_primary"],
            font=("Consolas", 10),
            justify=tk.LEFT,
            anchor="nw",
            padx=16,
            pady=14,
        ).pack(fill=tk.BOTH, expand=True, padx=16, pady=16)

    def _render_transfers(self) -> None:
        te = self.controller.transfer_engine
        candidates = te.search_players(min_ovr=70)[:8]

        def buy_top_candidate() -> None:
            for item in candidates:
                p = item["player"]
                if item["club_id"] != self.controller.user_club.id:
                    fee = min(p.market_value, max(250_000, int(self.controller.user_club.transfer_budget * 0.4)))
                    ok, msg = self.roadmap.scout_and_bid(p.id, offered_fee=fee, offered_wage=p.wage, contract_years=3)
                    messagebox.showinfo("Transfer Pazarligi", msg)
                    self._notify()
                    self.render("transfers")
                    return
            messagebox.showinfo("Transfer Pazarligi", "Uygun aday bulunamadi.")

        bar = tk.Frame(self.parent, bg=DARK_THEME["bg_card"])
        bar.pack(fill=tk.X, padx=16, pady=(10, 4))
        self._make_button(bar, "İlk Uygun Adayi Scout Et ve Teklif Ver", buy_top_candidate).pack(side=tk.LEFT)

        lines = [f"Transfer Butcesi: EUR {self.controller.user_club.transfer_budget:,}  |  Donem: {'ACIK' if te.transfer_window_open else 'KAPALI'}", ""]
        for item in candidates:
            p = item["player"]
            lines.append(f"- {p.name} ({p.position}, {p.age}y) | OVR {p.ovr} | Kulup: {item['club_name']} | Deger: EUR {p.market_value:,}")
        if te.history:
            lines.append("\nSon Transferler:")
            for h in te.history[-5:]:
                lines.append(f"* Hafta {h.week}: {h.player_name} (EUR {h.fee:,})")
        tk.Label(
            self.parent,
            text="\n".join(lines),
            bg=DARK_THEME["bg_card_alt"],
            fg=DARK_THEME["text_primary"],
            font=("Consolas", 9),
            justify=tk.LEFT,
            anchor="nw",
            padx=16,
            pady=12,
        ).pack(fill=tk.BOTH, expand=True, padx=16, pady=(4, 14))

    def _render_training(self) -> None:
        tr = self.controller.training
        bar = tk.Frame(self.parent, bg=DARK_THEME["bg_card"])
        bar.pack(fill=tk.X, padx=16, pady=12)
        for foc in TRAINING_FOCUSES[:4]:
            self._make_button(bar, foc, lambda f=foc: (tr.run_daily_session(f), self.render("training"))).pack(side=tk.LEFT, padx=(0, 6))
        self._make_button(bar, "Altyapi Genci Uret", lambda: (tr.generate_youth_intake(1), self.render("training")), "accent_secondary").pack(side=tk.LEFT)

        logs = [e.summary for e in tr.history[-6:]] or ["Henuz antrenman yapilmadi."]
        youths = [f"Altyapi Adayi: {y.name} ({y.position}, {y.age}y) OVR {y.ovr} / POT {y.potential}" for y in tr.youth_academy[-4:]]
        tk.Label(
            self.parent,
            text="\n".join(logs + [""] + youths),
            bg=DARK_THEME["bg_card_alt"],
            fg=DARK_THEME["text_primary"],
            font=("Consolas", 10),
            justify=tk.LEFT,
            anchor="nw",
            padx=16,
            pady=12,
        ).pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 16))

    def _render_news(self) -> None:
        media = self.controller.media
        bar = tk.Frame(self.parent, bg=DARK_THEME["bg_card"])
        bar.pack(fill=tk.X, padx=16, pady=12)
        self._make_button(bar, "Basin Toplantisi (Iddiali)", lambda: (media.hold_press_conference(self.controller.current_week, "Sampiyonluk hedefi?", "confident"), self.render("news"))).pack(side=tk.LEFT, padx=(0, 8))
        self._make_button(bar, "Dunya Gundemi Ekle", lambda: (media.publish_world_event(self.controller.current_week, "Transfer Dedikodusu", "Avrupa kulupleri genc yetenekleri izliyor."), self.render("news")), "accent_secondary").pack(side=tk.LEFT)

        items = [f"[{n.week}.H | {n.category.upper()}] {n.headline}\n    {n.body}" for n in media.feed[:8]] or ["Henuz haber bulunmuyor."]
        tk.Label(
            self.parent,
            text="\n\n".join(items),
            bg=DARK_THEME["bg_card_alt"],
            fg=DARK_THEME["text_primary"],
            font=("Segoe UI", 10),
            justify=tk.LEFT,
            anchor="nw",
            padx=16,
            pady=12,
        ).pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 16))

    def _render_saves(self) -> None:
        saves = self.controller.save_system.list_saves()
        bar = tk.Frame(self.parent, bg=DARK_THEME["bg_card"])
        bar.pack(fill=tk.X, padx=16, pady=12)

        def do_save() -> None:
            self.roadmap.save_all_state("kariyer_slot_1")
            messagebox.showinfo("Kayit", "Oyun 'kariyer_slot_1' slotuna kaydedildi.")
            self.render("saves")

        def do_load() -> None:
            if not self.controller.save_system.list_saves():
                messagebox.showwarning("Yukleme", "Kayitli slot bulunamadi.")
                return
            slot = self.controller.save_system.list_saves()[0]["slot"]
            self.controller.load_slot(slot)
            self._notify()
            self.render("saves")

        def copy_exe_cmd() -> None:
            cmd = self.roadmap.pyinstaller_build_command()
            self.parent.clipboard_clear()
            self.parent.clipboard_append(cmd)
            messagebox.showinfo("PyInstaller EXE", f"Komut panoya kopyalandi:\n{cmd}")

        self._make_button(bar, "Kaydet (kariyer_slot_1)", do_save).pack(side=tk.LEFT, padx=(0, 8))
        self._make_button(bar, "İlk Kaydi Yukle", do_load, "accent_secondary").pack(side=tk.LEFT, padx=(0, 8))
        self._make_button(bar, "EXE Komutunu Kopyala", copy_exe_cmd, "accent_warning").pack(side=tk.LEFT)

        lines = [f"- {s['slot']} | Sezon: {s['season']} | Hafta: {s['week']} | {s['saved_at']}" for s in saves] or ["Kayitli slot yok."]
        lines.append("\nPyInstaller EXE Komutu:\n" + self.roadmap.pyinstaller_build_command())
        tk.Label(
            self.parent,
            text="Mevcut Kayitlar:\n" + "\n".join(lines),
            bg=DARK_THEME["bg_card_alt"],
            fg=DARK_THEME["text_primary"],
            font=("Consolas", 9),
            justify=tk.LEFT,
            anchor="nw",
            padx=16,
            pady=14,
        ).pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 16))
