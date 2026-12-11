from __future__ import annotations

import tkinter as tk

from app.stonic_bridge.stonic_bridge_loader import (
    get_theme_preset,
    load_stonic_bridge_context,
    toggle_internet_state,
)


class StonicSidebarControls:
    def __init__(
        self,
        parent: tk.Misc,
        on_theme_change=None,
        on_internet_change=None,
    ) -> None:
        self.parent = parent
        self.on_theme_change = on_theme_change
        self.on_internet_change = on_internet_change
        self.ctx = load_stonic_bridge_context()
        self.active_theme = "cyan"
        self.internet_var = tk.BooleanVar(
            value=bool(self.ctx.get("internet_enabled", True))
        )

        self.frame = tk.Frame(
            parent,
            bg="#091C3B",
            highlightbackground="#1D8FE1",
            highlightthickness=1,
            padx=6,
            pady=6,
        )
        self.frame.pack(side=tk.BOTTOM, fill=tk.X, pady=(6, 0))

        tk.Label(
            self.frame,
            text="STONIC BRIDGE",
            bg="#091C3B",
            fg="#38BDF8",
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w")

        voice_tag = (
            "Voice: Ready"
            if self.ctx.get("stonic_voice_available")
            else "Voice: Offline"
        )
        tk.Label(
            self.frame,
            text=voice_tag,
            bg="#091C3B",
            fg="#93C5FD",
            font=("Segoe UI", 7),
        ).pack(anchor="w", pady=(0, 4))

        row = tk.Frame(self.frame, bg="#091C3B")
        row.pack(fill=tk.X, pady=(0, 4))

        self._theme_btns: dict[str, tk.Button] = {}
        for name in ("cyan", "emerald", "crimson"):
            btn = tk.Button(
                row,
                text=name[:3].upper(),
                bg="#12264F",
                fg="#F8FAFC",
                font=("Segoe UI", 7, "bold"),
                relief=tk.FLAT,
                padx=4,
                pady=2,
                command=lambda t=name: self.select_theme(t),
            )
            btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=1)
            self._theme_btns[name] = btn

        self.btn_net = tk.Button(
            self.frame,
            text="",
            font=("Segoe UI", 8, "bold"),
            relief=tk.FLAT,
            pady=4,
            command=self.toggle_internet,
        )
        self.btn_net.pack(fill=tk.X)
        self._refresh_net_btn()
        self._highlight_theme()

    def _highlight_theme(self) -> None:
        for key, btn in self._theme_btns.items():
            btn.configure(bg="#1D4ED8" if key == self.active_theme else "#12264F")

    def select_theme(self, theme_name: str) -> dict:
        preset = get_theme_preset(theme_name)
        self.active_theme = (theme_name or "cyan").strip().lower()
        self._highlight_theme()
        if callable(self.on_theme_change):
            self.on_theme_change(self.active_theme, preset)
        return preset

    def _refresh_net_btn(self) -> None:
        enabled = bool(self.internet_var.get())
        self.btn_net.configure(
            text="INTERNET: ON" if enabled else "INTERNET: OFF",
            bg="#065F46" if enabled else "#7F1D1D",
            fg="#ECFDF5" if enabled else "#FEE2E2",
        )

    def toggle_internet(self) -> dict:
        next_state = not bool(self.internet_var.get())
        result = toggle_internet_state(next_state)
        actual = bool(result.get("internet_enabled", next_state))
        self.internet_var.set(actual)
        self._refresh_net_btn()
        if callable(self.on_internet_change):
            self.on_internet_change(actual, result)
        return result
