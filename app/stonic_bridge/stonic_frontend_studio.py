from __future__ import annotations
from pathlib import Path
import tkinter as tk
from app.stonic_bridge.stonic_bridge_loader import get_theme_preset, load_stonic_bridge_context, toggle_internet_state
WORKING_COPY_DIR = Path(r"E:\Personal-AI-Agent\temp\ui_working_copy")
UNPACKED_DIST_DIR = Path(r"E:\Personal-AI-Agent\app\frontend")
class StonicFrontendPanel:
    def __init__(self, parent: tk.Misc, gate=None, learner=None, on_theme_change=None, on_internet_change=None) -> None:
        self.parent = parent
        self.gate = gate
        self.learner = learner
        self.on_theme_change = on_theme_change
        self.on_internet_change = on_internet_change
        self.ctx = load_stonic_bridge_context()
        self.active_theme = "cyan"
        self._photo_refs: list[tk.PhotoImage] = []
        self.frame = tk.Frame(parent, bg="#061326", highlightbackground="#1D8FE1", highlightthickness=1, padx=10, pady=8)
        top = tk.Frame(self.frame, bg="#061326")
        top.pack(fill=tk.X)
        self.lbl_title = tk.Label(top, text="STONIC STUDIO FRONTEND", bg="#061326", fg="#38BDF8", font=("Segoe UI", 10, "bold"))
        self.lbl_title.pack(side=tk.LEFT)
        logo_file = Path(self.ctx.get("logo_path") or "")
        if not logo_file.exists() and (UNPACKED_DIST_DIR / "logo_withoutbackground.png").exists():
            logo_file = UNPACKED_DIST_DIR / "logo_withoutbackground.png"
        self.lbl_logo = tk.Label(top, bg="#061326")
        self.lbl_logo.pack(side=tk.RIGHT)
        if logo_file.exists():
            try:
                img = tk.PhotoImage(file=str(logo_file))
                w = max(1, img.width() // 6)
                img = img.subsample(w, w) if img.width() > 36 else img
                self._photo_refs.append(img)
                self.lbl_logo.configure(image=img)
            except Exception:
                self.lbl_logo.configure(text="STONIC", fg="#38BDF8", font=("Segoe UI", 9, "bold"))
        ctrl_row = tk.Frame(self.frame, bg="#061326")
        ctrl_row.pack(fill=tk.X, pady=(6, 4))
        for t_name in ("cyan", "emerald", "crimson"):
            tk.Button(ctrl_row, text=t_name.upper(), bg="#0F2547", fg="#F8FAFC", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=8, pady=3, command=lambda n=t_name: self.apply_theme(n)).pack(side=tk.LEFT, padx=(0, 4))
        self.btn_net = tk.Button(ctrl_row, text="", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=8, pady=3, command=self.toggle_internet_gated)
        self.btn_net.pack(side=tk.LEFT, padx=(0, 4))
        self.btn_voice_gate = tk.Button(ctrl_row, text="", bg="#1E293B", fg="#E2E8F0", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=8, pady=3, command=lambda: self.toggle_gated_capability("microphone_access", "voice_enabled"))
        self.btn_voice_gate.pack(side=tk.LEFT, padx=(0, 4))
        self.btn_screen_gate = tk.Button(ctrl_row, text="", bg="#1E293B", fg="#E2E8F0", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=8, pady=3, command=lambda: self.toggle_gated_capability("screen_capture", "screen_enabled"))
        self.btn_screen_gate.pack(side=tk.LEFT)
        summary_txt = self._build_memory_summary()
        self.lbl_mem = tk.Label(self.frame, text=summary_txt, bg="#061326", fg="#CBD5E1", font=("Segoe UI", 8), anchor="w", justify="left")
        self.lbl_mem.pack(fill=tk.X)
        self._refresh_buttons()
    def _build_memory_summary(self) -> str:
        soul = (self.ctx.get("soul_text") or "").strip().splitlines()
        mem = (self.ctx.get("memory_text") or "").strip().splitlines()
        wc_ok = WORKING_COPY_DIR.exists()
        return f"WorkingCopy={wc_ok} | Soul={soul[0] if soul else "none"} | Memory={mem[0] if mem else "none"}"
    def _refresh_buttons(self) -> None:
        net_on = bool(self.ctx.get("internet_enabled", False))
        voice_on = bool(self.ctx.get("voice_enabled", False))
        screen_on = bool(self.ctx.get("screen_enabled", False))
        self.btn_net.configure(text="INTERNET: ON" if net_on else "INTERNET: OFF", bg="#065F46" if net_on else "#7F1D1D", fg="#ECFDF5" if net_on else "#FEE2E2")
        self.btn_voice_gate.configure(text="VOICE PERM: GRANTED" if voice_on else "VOICE PERM: ASK/OFF")
        self.btn_screen_gate.configure(text="SCREEN PERM: GRANTED" if screen_on else "SCREEN PERM: ASK/OFF")
    def apply_theme(self, theme_name: str) -> dict:
        key = (theme_name or "cyan").strip().lower()
        preset = get_theme_preset(key)
        self.active_theme = key
        accent = preset.get("accent") or "#38BDF8"
        border = preset.get("border") or "#1D8FE1"
        self.frame.configure(highlightbackground=border)
        self.lbl_title.configure(fg=accent)
        if callable(self.on_theme_change):
            self.on_theme_change(key, preset)
        return preset
    def toggle_internet_gated(self) -> dict:
        current = bool(self.ctx.get("internet_enabled", False))
        target = not current
        res = toggle_internet_state(target)
        self.ctx["internet_enabled"] = bool(res.get("internet_enabled", target))
        self._refresh_buttons()
        if callable(self.on_internet_change):
            self.on_internet_change(self.ctx["internet_enabled"], res)
        return res
    def toggle_gated_capability(self, gate_key: str, ctx_key: str) -> bool:
        next_val = not bool(self.ctx.get(ctx_key, False))
        if self.gate is not None and hasattr(self.gate, "set_permission"):
            try:
                self.gate.set_permission(gate_key, next_val, reason="explicit_stonic_ui_toggle")
            except Exception:
                pass
        self.ctx[ctx_key] = next_val
        self._refresh_buttons()
        return next_val
