"""Onitok Studio Desktop. Launch with Python 3.10+ and Tk."""

import http.client
import os
import threading
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk

from bridge import NAME, ORIGIN, Session, create, generate, local, models, serve


class Studio:
    def __init__(self, root):
        self.root = root
        self.server = None
        self.root.title("Onitok Studio · Desktop")
        root.geometry("790x740")
        root.minsize(674, 698)
        style = ttk.Style(root)
        style.theme_use("clam")
        bg, panel, mint, lime = "#10191c", "#1a292d", "#66dec9", "#b9f667"
        root.configure(background=bg)
        style.configure(
            ".",
            background=bg,
            foreground="#edf4f4",
            bordercolor="#3e5155",
            focuscolor=mint,
            lightcolor=bg,
            darkcolor=bg,
        )
        style.configure("TNotebook.Tab", padding=(12, 8), background=panel)
        style.map(
            "TNotebook.Tab",
            background=[("selected", lime)],
            foreground=[("selected", bg)],
        )
        style.configure("TButton", background=panel, foreground=mint, padding=(10, 6))
        style.map("TButton", background=[("active", "#2a4147")])
        for kind in ("TCombobox", "TEntry", "TSpinbox"):
            style.configure(kind, fieldbackground=panel, padding=5, arrowcolor=mint)
            style.map(
                kind,
                fieldbackground=[("readonly", panel)],
                foreground=[("readonly", "#edf4f4")],
            )
        root.option_add("*Text.background", panel)
        root.option_add("*Text.foreground", "#edf4f4")
        root.option_add("*Text.insertBackground", mint)
        root.option_add("*Text.relief", "flat")
        root.option_add("*Text.padX", 8)
        root.option_add("*Text.padY", 6)
        root.protocol("WM_DELETE_WINDOW", self.quit)
        frame = ttk.Frame(root, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(
            frame,
            text="onitok  /  Studio Desktop",
            foreground=lime,
            font=("TkDefaultFont", 19, "bold"),
        ).pack(anchor="w")
        ttk.Label(
            frame,
            text="Ollama na tym komputerze   •   Lokalny dostęp przez TellMesh wyłącznie po włączeniu",
        ).pack(anchor="w", pady=6)
        self.tabs = ttk.Notebook(frame)
        self.tabs.pack(expand=True, fill="both", pady=8)
        design = ttk.Frame(self.tabs, padding=16)
        share = ttk.Frame(self.tabs, padding=16)
        self.tabs.add(design, text="  Modele lokalne  ")
        self.tabs.add(share, text="  Udostępnianie  ")
        self.name = tk.StringVar(value="onitok-asystent")
        self.base = tk.StringVar()
        self.status = tk.StringVar(value="Wybierz model lub otwórz udostępnianie.")
        self.device = tk.StringVar()
        self.temp = tk.DoubleVar(value=0.3)
        self.active = tk.StringVar(value="Udostępnianie wyłączone")
        self.code = tk.StringVar()
        self.path = tk.StringVar()
        row = ttk.Frame(design)
        row.pack(fill="x")
        ttk.Label(row, text="Ollama").pack(side="left", padx=4)
        self.combo = ttk.Combobox(row, textvariable=self.base, state="readonly")
        self.combo.pack(side="left", expand=True, fill="x", padx=8)
        ttk.Button(row, text="Odśwież", command=self.refresh).pack()
        ttk.Label(
            design,
            text="Nazwa wariantu i alias w API  ·  onitok- + małe litery, cyfry i łączniki",
        ).pack(anchor="w", pady=(14, 3))
        ttk.Entry(design, textvariable=self.name).pack(fill="x")
        ttk.Label(design, text="Instrukcja systemowa").pack(anchor="w", pady=(10, 3))
        self.system = tk.Text(design, height=4, wrap="word")
        self.system.pack(fill="x")
        self.system.insert("1.0", "Odpowiadaj krótko po polsku.")
        row = ttk.Frame(design)
        row.pack(fill="x", pady=10)
        ttk.Label(row, text="Temperatura").pack(side="left")
        ttk.Spinbox(
            row, from_=0, to=1.5, increment=0.1, textvariable=self.temp, width=6
        ).pack(side="left", padx=8)
        ttk.Button(row, text="Utwórz wariant w Ollama", command=self.save).pack(
            side="right"
        )
        ttk.Label(design, text="Test wybranego modelu z listy Ollama").pack(anchor="w")
        self.prompt = tk.Text(design, height=3, wrap="word")
        self.prompt.pack(fill="x", pady=4)
        self.prompt.insert("1.0", "Czym jest mały model językowy?")
        ttk.Button(design, text="Generuj lokalnie", command=self.test).pack(anchor="w")
        self.answer = tk.Text(design, height=5, wrap="word", state="disabled")
        self.answer.pack(fill="both", expand=True, pady=6)
        self.label(
            share,
            "1. Ustaw nazwę w zakładce modeli. Wybierz zainstalowany model albo otwórz kartę Studio z identycznym aliasem. Publikowany jest tylko jeden model, do 60 minut.",
        )
        row = ttk.Frame(share)
        row.pack(fill="x", pady=8)
        ttk.Button(
            row, text="Włącz wybrany model", command=lambda: self.start(False)
        ).pack(side="left")
        ttk.Button(
            row, text="Połącz kartę WASM", command=lambda: self.start(True)
        ).pack(side="left", padx=5)
        ttk.Button(row, text="Zatrzymaj", command=self.stop).pack(side="right")
        ttk.Label(share, textvariable=self.active).pack(anchor="w")
        self.label(share, "Kod dla karty app.onitok.com · jednorazowy, 3 minuty")
        ttk.Entry(share, textvariable=self.code, state="readonly").pack(fill="x")
        self.label(
            share,
            "2. Agent i Studio muszą mieć ten sam TELLMESH_LLM_API_KEY. Na sparowanym urządzeniu skonfiguruj lokalny backend poleceniem poniżej. Zastępuje ono dotychczasowe operacje llm/* agenta. Zachowaj kopię konfiguracji.",
        )
        cmd = tk.StringVar(
            value="tellmesh-node expose-llm --backend http://127.0.0.1:17433 --api openai"
        )
        self.cmd = cmd
        ttk.Entry(share, textvariable=cmd, state="readonly").pack(fill="x", pady=5)
        self.label(
            share,
            "3. Odśwież agenta i synchronizację w OQLLM. Zatwierdź dostęp w TellMesh. Wpisz identyfikator urządzenia, aby zbudować nazwę modelu dla API.",
        )
        ttk.Entry(share, textvariable=self.device).pack(fill="x")
        ttk.Entry(share, textvariable=self.path, state="readonly").pack(
            fill="x", pady=5
        )
        ttk.Button(
            share,
            text="Przewodnik i adresy API ↗",
            command=lambda: webbrowser.open(ORIGIN + "/guide.html"),
        ).pack(anchor="w")
        self.device.trace_add("write", self.route)
        self.name.trace_add("write", self.route)
        ttk.Label(frame, textvariable=self.status, wraplength=640).pack(anchor="w")
        self.refresh()
        self.monitor()

    def label(self, parent, text):
        ttk.Label(parent, text=text, wraplength=555, justify="left").pack(
            anchor="w", pady=(9, 3)
        )

    def route(self, *args):
        import re

        d = self.device.get().strip()
        n = self.server.session.alias if self.server else self.name.get()
        self.path.set(
            "tellmesh/" + d + "/" + n + ":latest"
            if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", d) and NAME.fullmatch(n)
            else ""
        )

    def job(self, call, done):
        def work():
            try:
                result = call()
            except (
                ValueError,
                KeyError,
                TypeError,
                OSError,
                http.client.HTTPException,
            ) as exc:
                msg = (
                    str(exc)
                    if type(exc) == ValueError
                    else "Sprawdź, czy Ollama działa na 127.0.0.1:11434."
                )
                self.root.after(0, self.status.set, msg)
                return
            self.root.after(0, done, result)

        self.status.set("Trwa operacja lokalna…")
        threading.Thread(target=work, daemon=True).start()

    def refresh(self, select=""):
        def update(names):
            self.combo.configure(values=names)
            self.base.set(select if select in names else next(iter(names), ""))
            self.status.set("Modele lokalne: " + str(len(names)))

        self.job(models, update)

    def save(self):
        try:
            t = self.temp.get()
        except tk.TclError:
            return self.status.set("Sprawdź temperaturę.")
        args = (self.base.get(), self.name.get(), self.system.get("1.0", "end-1c"), t)
        if messagebox.askokcancel(
            "Nowy wariant",
            "Utworzyć trwały model "
            + args[1]
            + " na bazie "
            + args[0]
            + " w lokalnej Ollama?",
        ):
            self.job(lambda: create(*args), self.refresh)

    def test(self):
        name = self.base.get()
        prompt = self.prompt.get("1.0", "end-1c")

        def update(value):
            self.answer.configure(state="normal")
            self.answer.delete("1.0", "end")
            self.answer.insert("1.0", value)
            self.answer.configure(state="disabled")
            self.status.set("Zakończono lokalnie.")

        self.job(lambda: generate(name, prompt, 256), update)

    def start(self, tab):
        if self.server:
            return self.status.set("Najpierw zatrzymaj poprzednią sesję.")
        model = None if tab else self.base.get()
        key = os.environ.get("TELLMESH_LLM_API_KEY", "")
        if not key:
            return self.status.set(
                "Brak TELLMESH_LLM_API_KEY. Otwórz przewodnik. Klucz jest potrzebny tylko do udostępniania."
            )
        if not messagebox.askokcancel(
            "Dostęp do modelu",
            "Włączyć lokalny dostęp do "
            + (model or "karty WASM")
            + " przez godzinę? Posiadacz klucza agenta będzie mógł wysyłać pytania. Sprawdź bieżące zgody TellMesh.",
        ):
            return
        try:
            if model is not None:
                local(model)
            session = Session(self.name.get(), key, model)
            self.server = serve(session)
        except (
            ValueError,
            KeyError,
            TypeError,
            OSError,
            http.client.HTTPException,
        ) as e:
            return self.status.set(
                str(e)
                if type(e) == ValueError
                else "Sprawdź model oraz dostępność portu 17433."
            )
        self.route()
        if tab:
            self.code.set(session.code)
            webbrowser.open(ORIGIN)
        self.status.set(
            "Adapter działa lokalnie. O dostępie zewnętrznym decyduje TellMesh."
        )
        self.update_status()

    def update_status(self):
        import time

        if not self.server:
            return
        s = self.server.session
        if (
            not s.active
            or time.monotonic() >= s.until
            or (
                not s.model
                and (
                    (not s.session and time.monotonic() >= s.pair_until)
                    or (s.session and not s.busy.locked() and not s.ready())
                )
            )
        ):
            self.stop()
            return
        if s.session:
            self.code.set("")
        self.active.set(
            s.model_id
            + " · "
            + (s.model or "WebAssembly")
            + " · "
            + ("gotowy" if s.ready() else "oczekiwanie na kartę")
        )

    def monitor(self):
        self.update_status()
        self.root.after(1500, self.monitor)

    def stop(self):
        if self.server:
            self.server.session.close()
            self.server.shutdown()
            self.server.server_close()
            self.server = None
        self.active.set("Udostępnianie wyłączone")
        self.status.set(
            "Lokalny adapter wyłączony. Cofnij też zbędne zgody w TellMesh."
        )
        self.code.set("")
        self.route()

    def quit(self):
        self.stop()
        self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    app = Studio(window)
    window.mainloop()
