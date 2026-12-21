"""Simple tkinter GUI for Easy Monero Miner."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from . import __version__
from .limits import DUTY_MAX_PERCENT, DUTY_MIN_PERCENT, logical_cpu_count, max_threads
from .network_policy import NETWORK_POLICY_TEXT
from .paths import find_xmrig
from .settings import Settings, load_settings, save_settings
from .supervisor import MinerSupervisor


class MinerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Easy Monero Miner")
        self.root.minsize(640, 520)
        self.supervisor = MinerSupervisor()
        self.cpu_count = logical_cpu_count()
        self.thread_cap = max_threads(self.cpu_count)
        self.settings = load_settings()

        self.pool_var = tk.StringVar(value=self.settings.pool_url)
        self.wallet_var = tk.StringVar(value=self.settings.wallet)
        self.worker_var = tk.StringVar(value=self.settings.worker)
        default_threads = self.settings.threads if self.thread_cap >= 1 else 1
        if self.thread_cap >= 1:
            default_threads = min(max(1, default_threads), self.thread_cap)
        self.threads_var = tk.IntVar(value=default_threads)
        self.duty_enabled_var = tk.BooleanVar(value=self.settings.duty_enabled)
        self.duty_min_var = tk.IntVar(value=self.settings.duty_min)
        self.duty_max_var = tk.IntVar(value=self.settings.duty_max)
        self.tls_var = tk.BooleanVar(value=self.settings.tls)
        self.status_var = tk.StringVar(value="stopped")
        self.hashrate_var = tk.StringVar(value="n/a")
        self.shares_var = tk.StringVar(value="0 / 0")
        self.duty_now_var = tk.StringVar(value="100%")
        self.cpu_var = tk.StringVar(value=self._cpu_label())

        self._build()
        self._toggle_duty_controls()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(400, self._refresh)

    def _cpu_label(self) -> str:
        if self.thread_cap < 1:
            return f"Logical CPUs: {self.cpu_count}. Mining needs at least 2."
        return (
            f"Logical CPUs: {self.cpu_count}. "
            f"Hard cap: {self.thread_cap} thread(s) (half of nproc)."
        )

    def _build(self) -> None:
        pad = {"padx": 8, "pady": 4}
        frame = ttk.Frame(self.root, padding=10)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="Pool (host:port)").grid(row=0, column=0, sticky="w", **pad)
        ttk.Entry(frame, textvariable=self.pool_var, width=48).grid(row=0, column=1, columnspan=3, sticky="ew", **pad)

        ttk.Label(frame, text="Wallet address").grid(row=1, column=0, sticky="w", **pad)
        ttk.Entry(frame, textvariable=self.wallet_var, width=48).grid(row=1, column=1, columnspan=3, sticky="ew", **pad)

        ttk.Label(frame, text="Worker / password").grid(row=2, column=0, sticky="w", **pad)
        ttk.Entry(frame, textvariable=self.worker_var, width=24).grid(row=2, column=1, sticky="w", **pad)
        ttk.Checkbutton(frame, text="Use TLS (stratum+ssl)", variable=self.tls_var).grid(
            row=2, column=2, columnspan=2, sticky="w", **pad
        )

        ttk.Label(frame, text="CPU threads").grid(row=3, column=0, sticky="w", **pad)
        thread_max = max(1, self.thread_cap)
        self.thread_spin = tk.Spinbox(
            frame,
            from_=1,
            to=thread_max,
            textvariable=self.threads_var,
            width=6,
            state="readonly" if self.thread_cap >= 1 else "disabled",
        )
        self.thread_spin.grid(row=3, column=1, sticky="w", **pad)
        ttk.Label(frame, textvariable=self.cpu_var).grid(row=3, column=2, columnspan=2, sticky="w", **pad)

        duty_box = ttk.LabelFrame(frame, text="Duty cycle", padding=8)
        duty_box.grid(row=4, column=0, columnspan=4, sticky="ew", **pad)
        ttk.Checkbutton(
            duty_box,
            text="Enable duty cycle (off = selected cores run at 100%)",
            variable=self.duty_enabled_var,
            command=self._toggle_duty_controls,
        ).grid(row=0, column=0, columnspan=4, sticky="w")
        ttk.Label(duty_box, text="Minimum %").grid(row=1, column=0, sticky="w", pady=4)
        self.duty_min_spin = tk.Spinbox(
            duty_box,
            from_=DUTY_MIN_PERCENT,
            to=DUTY_MAX_PERCENT,
            textvariable=self.duty_min_var,
            width=6,
        )
        self.duty_min_spin.grid(row=1, column=1, sticky="w", padx=6)
        ttk.Label(duty_box, text="Maximum %").grid(row=1, column=2, sticky="w")
        self.duty_max_spin = tk.Spinbox(
            duty_box,
            from_=DUTY_MIN_PERCENT,
            to=DUTY_MAX_PERCENT,
            textvariable=self.duty_max_var,
            width=6,
        )
        self.duty_max_spin.grid(row=1, column=3, sticky="w", padx=6)
        ttk.Label(
            duty_box,
            text="Allowed range: 10-20% up to 10-90%, or any min/max pair in between.",
        ).grid(row=2, column=0, columnspan=4, sticky="w")

        policy = ttk.LabelFrame(frame, text="Connections", padding=8)
        policy.grid(row=5, column=0, columnspan=4, sticky="ew", **pad)
        ttk.Label(policy, text=NETWORK_POLICY_TEXT, wraplength=600, justify=tk.LEFT).pack(anchor="w")

        buttons = ttk.Frame(frame)
        buttons.grid(row=6, column=0, columnspan=4, sticky="w", **pad)
        self.start_btn = ttk.Button(buttons, text="Start", command=self._start)
        self.start_btn.pack(side=tk.LEFT, padx=(0, 6))
        self.stop_btn = ttk.Button(buttons, text="Stop", command=self._stop, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(buttons, text="About", command=self._about).pack(side=tk.LEFT)

        stats = ttk.Frame(frame)
        stats.grid(row=7, column=0, columnspan=4, sticky="ew", **pad)
        ttk.Label(stats, text="Status:").pack(side=tk.LEFT)
        ttk.Label(stats, textvariable=self.status_var).pack(side=tk.LEFT, padx=(4, 16))
        ttk.Label(stats, text="Hashrate:").pack(side=tk.LEFT)
        ttk.Label(stats, textvariable=self.hashrate_var).pack(side=tk.LEFT, padx=(4, 16))
        ttk.Label(stats, text="Accepted/Rejected:").pack(side=tk.LEFT)
        ttk.Label(stats, textvariable=self.shares_var).pack(side=tk.LEFT, padx=(4, 16))
        ttk.Label(stats, text="Duty now:").pack(side=tk.LEFT)
        ttk.Label(stats, textvariable=self.duty_now_var).pack(side=tk.LEFT, padx=(4, 0))

        self.log = tk.Text(frame, height=14, width=80, state=tk.DISABLED, wrap=tk.NONE)
        self.log.grid(row=8, column=0, columnspan=4, sticky="nsew", **pad)
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(8, weight=1)

        if self.thread_cap < 1:
            self.start_btn.configure(state=tk.DISABLED)

    def _toggle_duty_controls(self) -> None:
        state = tk.NORMAL if self.duty_enabled_var.get() else tk.DISABLED
        self.duty_min_spin.configure(state=state)
        self.duty_max_spin.configure(state=state)

    def _collect_settings(self) -> Settings:
        settings = Settings(
            pool_url=self.pool_var.get(),
            wallet=self.wallet_var.get(),
            worker=self.worker_var.get(),
            threads=int(self.threads_var.get()),
            duty_enabled=bool(self.duty_enabled_var.get()),
            duty_min=int(self.duty_min_var.get()),
            duty_max=int(self.duty_max_var.get()),
            tls=bool(self.tls_var.get()),
        )
        return settings.validate(self.cpu_count)

    def _start(self) -> None:
        try:
            settings = self._collect_settings()
            find_xmrig()
            save_settings(settings)
            self.supervisor.start(settings)
        except Exception as exc:
            messagebox.showerror("Cannot start", str(exc))
            return
        self.start_btn.configure(state=tk.DISABLED)
        self.stop_btn.configure(state=tk.NORMAL)
        self.status_var.set("starting")

    def _stop(self) -> None:
        self.supervisor.stop()
        self.start_btn.configure(state=tk.NORMAL if self.thread_cap >= 1 else tk.DISABLED)
        self.stop_btn.configure(state=tk.DISABLED)
        self.status_var.set("stopped")
        self.hashrate_var.set("n/a")
        self.duty_now_var.set("100%")

    def _refresh(self) -> None:
        if self.supervisor.running or self.supervisor.status != "stopped":
            self.status_var.set(self.supervisor.status)
            self.hashrate_var.set(self.supervisor.hashrate)
            self.shares_var.set(f"{self.supervisor.accepted} / {self.supervisor.rejected}")
            self.duty_now_var.set(f"{self.supervisor.current_duty}%")
            self._render_log()
            if not self.supervisor.running and self.stop_btn["state"] == tk.NORMAL:
                self._stop()
        self.root.after(400, self._refresh)

    def _render_log(self) -> None:
        lines = list(self.supervisor.log_lines)[-200:]
        text = "\n".join(lines)
        self.log.configure(state=tk.NORMAL)
        self.log.delete("1.0", tk.END)
        self.log.insert(tk.END, text)
        self.log.see(tk.END)
        self.log.configure(state=tk.DISABLED)

    def _about(self) -> None:
        messagebox.showinfo(
            "About Easy Monero Miner",
            "Easy Monero Miner {version}\n"
            "Copyright (C) 2026 Arkfile\n\n"
            "This program comes with ABSOLUTELY NO WARRANTY.\n"
            "This is free software, licensed under the GNU GPL v3 or later.\n"
            "See LICENSE and NOTICE.\n\n"
            "Mining is done by a modified XMRig 6.27.0 with developer\n"
            "donations removed. This is not official XMRig.\n\n"
            "{policy}".format(version=__version__, policy=NETWORK_POLICY_TEXT),
        )

    def _on_close(self) -> None:
        if self.supervisor.running:
            self.supervisor.stop()
        self.root.destroy()


def run_gui() -> None:
    root = tk.Tk()
    MinerApp(root)
    root.mainloop()
