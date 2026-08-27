"""System Doctor: asistente local para supervisar y diagnosticar Windows.

Ejecutar: py main.py
Dependencia recomendada: py -m pip install psutil
"""

from __future__ import annotations

import os
import platform
import json
import shutil
import subprocess
import time
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import messagebox, scrolledtext, ttk

try:
    import psutil
except ImportError as error:  # Interfaz útil incluso con una instalación incompleta.
    raise SystemExit("Falta psutil. Instálalo con: py -m pip install psutil") from error


REFRESH_MS = 3000
WARNING_CPU = 85
WARNING_MEMORY = 85
WARNING_DISK = 90


@dataclass
class Snapshot:
    cpu: float
    memory: float
    memory_used_gb: float
    memory_total_gb: float
    disk: float
    disk_free_gb: float
    disk_total_gb: float
    sent_mb: float
    received_mb: float
    battery: float | None
    charging: bool | None
    processes: list[tuple[str, float, float]]
    alerts: list[str]


def gb(value: float) -> float:
    return value / (1024 ** 3)


def collect_snapshot() -> Snapshot:
    """Obtiene indicadores locales; no transmite datos a Internet."""
    cpu = psutil.cpu_percent(interval=0.35)
    memory_info = psutil.virtual_memory()
    root = os.environ.get("SystemDrive", "C:") + "\\"
    disk_info = shutil.disk_usage(root)
    network = psutil.net_io_counters()
    battery_info = psutil.sensors_battery()

    processes: list[tuple[str, float, float]] = []
    for process in psutil.process_iter(["name", "cpu_percent", "memory_percent"]):
        try:
            info = process.info
            processes.append((info["name"] or "Proceso desconocido", info["cpu_percent"] or 0.0,
                              info["memory_percent"] or 0.0))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    processes.sort(key=lambda item: item[1] + item[2], reverse=True)

    alerts: list[str] = []
    if cpu >= WARNING_CPU:
        alerts.append(f"CPU elevada ({cpu:.0f}%). Puede provocar lentitud, calor o ventiladores ruidosos.")
    if memory_info.percent >= WARNING_MEMORY:
        alerts.append(f"Memoria RAM elevada ({memory_info.percent:.0f}%). Hay riesgo de paginación y bloqueos.")
    disk_percent = 100 * (1 - disk_info.free / disk_info.total)
    if disk_percent >= WARNING_DISK:
        alerts.append(f"Unidad del sistema casi llena ({disk_percent:.0f}%). Libera espacio para evitar fallos de actualización.")
    if battery_info and battery_info.percent <= 20 and not battery_info.power_plugged:
        alerts.append(f"Batería baja ({battery_info.percent:.0f}%) y sin cargador conectado.")
    if not alerts:
        alerts.append("No se detectaron anomalías críticas en esta medición.")

    return Snapshot(
        cpu=cpu, memory=memory_info.percent, memory_used_gb=gb(memory_info.used),
        memory_total_gb=gb(memory_info.total), disk=disk_percent,
        disk_free_gb=gb(disk_info.free), disk_total_gb=gb(disk_info.total),
        sent_mb=network.bytes_sent / (1024 ** 2), received_mb=network.bytes_recv / (1024 ** 2),
        battery=battery_info.percent if battery_info else None,
        charging=battery_info.power_plugged if battery_info else None,
        processes=processes[:6], alerts=alerts,
    )


class SystemDoctor(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("System Doctor · Diagnóstico inteligente")
        self.geometry("1080x720")
        self.minsize(900, 620)
        self.configure(bg="#111827")
        self.snapshot: Snapshot | None = None
        self._build_ui()
        self.refresh()
        self.after(REFRESH_MS, self._auto_refresh)

    def _auto_refresh(self) -> None:
        """Mantiene las tarjetas y alertas sincronizadas con el equipo."""
        self.refresh()
        self.after(REFRESH_MS, self._auto_refresh)

    def _build_ui(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#111827")
        style.configure("Metric.TFrame", background="#1d2a3e")
        style.configure("Panel.TFrame", background="#1b283b")
        style.configure("TLabel", background="#111827", foreground="#e5e7eb", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI Semibold", 22), foreground="#f9fafb")
        style.configure("BrandAccent.TLabel", font=("Segoe UI Semibold", 22), foreground="#93c5fd")
        style.configure("Sub.TLabel", foreground="#9ca3af")
        style.configure("MetricTitle.TLabel", background="#1d2a3e", foreground="#95a9c5", font=("Segoe UI Semibold", 10))
        style.configure("Value.TLabel", background="#1d2a3e", foreground="#f9fafb", font=("Segoe UI Semibold", 20))
        style.configure("MetricInfo.TLabel", background="#1d2a3e", foreground="#cbd5e1")
        style.configure("PanelTitle.TLabel", background="#1b283b", foreground="#a8c9ff", font=("Segoe UI Semibold", 11))
        style.configure("PanelInfo.TLabel", background="#1b283b", foreground="#aebed2")
        style.configure("Action.TButton", font=("Segoe UI Semibold", 10), padding=9, background="#2868d8", foreground="white")
        style.map("Action.TButton", background=[("active", "#3b82f6")])
        style.configure("Secondary.TButton", font=("Segoe UI Semibold", 10), padding=9, background="#263854", foreground="#eaf2ff")
        style.map("Secondary.TButton", background=[("active", "#344b70")])

        header = ttk.Frame(self)
        header.pack(fill="x", padx=28, pady=(24, 8))
        brand = ttk.Frame(header)
        brand.pack(side="left")
        ttk.Label(brand, text="System", style="Title.TLabel").pack(side="left")
        ttk.Label(brand, text=" Doctor", style="BrandAccent.TLabel").pack(side="left")
        self.status = ttk.Label(header, text="Analizando dispositivo…", style="Sub.TLabel")
        self.status.pack(side="right", pady=8)
        ttk.Button(header, text="Abrir en JupyterLab", style="Action.TButton", command=self.open_jupyter).pack(side="right", padx=14)
        ttk.Button(header, text="Resumen visual", style="Secondary.TButton", command=self.show_diagnostic_image).pack(side="right")
        ttk.Label(self, text="Asistente local de diagnóstico · Los datos se analizan solo en este equipo", style="Sub.TLabel").pack(anchor="w", padx=30)

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", padx=28, pady=18)
        self.metric_labels: dict[str, ttk.Label] = {}
        for key, title in (("cpu", "CPU"), ("ram", "MEMORIA"), ("disk", "DISCO"), ("battery", "BATERÍA")):
            card = ttk.Frame(metrics, style="Metric.TFrame", padding=16)
            card.pack(side="left", fill="x", expand=True, padx=5)
            ttk.Label(card, text=title, style="MetricTitle.TLabel").pack(anchor="w")
            value = ttk.Label(card, text="--", style="Value.TLabel")
            value.pack(anchor="w", pady=(5, 2))
            detail = ttk.Label(card, text="Esperando medición", style="MetricInfo.TLabel")
            detail.pack(anchor="w")
            self.metric_labels[key] = value
            self.metric_labels[key + "_detail"] = detail

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=28, pady=(0, 25))
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=4)
        body.rowconfigure(0, weight=1)

        left = ttk.Frame(body, style="Panel.TFrame", padding=16)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 9))
        ttk.Label(left, text="Anomalías y procesos relevantes", style="PanelTitle.TLabel").pack(anchor="w")
        self.analysis = scrolledtext.ScrolledText(left, height=18, wrap="word", bg="#17253a", fg="#e5e7eb",
                                                   insertbackground="white", relief="flat", font=("Segoe UI", 10), padx=10, pady=10)
        self.analysis.pack(fill="both", expand=True, pady=(10, 0))
        self.analysis.configure(state="disabled")

        right = ttk.Frame(body, style="Panel.TFrame", padding=16)
        right.grid(row=0, column=1, sticky="nsew", padx=(9, 0))
        ttk.Label(right, text="Consulta al asistente IA", style="PanelTitle.TLabel").pack(anchor="w")
        ttk.Label(right, text="Describe un síntoma o pregunta por el estado del equipo.", style="PanelInfo.TLabel").pack(anchor="w", pady=(4, 8))
        prompt = ttk.Frame(right, style="Panel.TFrame")
        prompt.pack(fill="x")
        self.question = ttk.Entry(prompt, font=("Segoe UI", 11))
        self.question.pack(side="left", fill="x", expand=True)
        self.question.bind("<Return>", lambda _event: self.answer())
        ttk.Button(prompt, text="Diagnosticar", style="Action.TButton", command=self.answer).pack(side="right", padx=(8, 0))
        self.response = scrolledtext.ScrolledText(right, height=15, wrap="word", bg="#17253a", fg="#dbeafe",
                                                   insertbackground="white", relief="flat", font=("Segoe UI", 10), padx=10, pady=10)
        self.response.pack(fill="both", expand=True, pady=(10, 0))
        self._write(self.response, "Haz una pregunta o actualiza el análisis para recibir un diagnóstico contextual.")

    def open_jupyter(self) -> None:
        """Exporta un notebook con la muestra actual y lo abre en JupyterLab."""
        if not self.snapshot:
            self.refresh()
        if not self.snapshot:
            messagebox.showerror("System Doctor", "No se pudo obtener una medición para exportar.")
            return
        s = self.snapshot
        destination = Path.cwd() / "reportes_jupyter"
        destination.mkdir(exist_ok=True)
        notebook_path = destination / f"diagnostico_{time.strftime('%Y%m%d_%H%M%S')}.ipynb"
        data = {
            "cpu_percent": s.cpu, "memory_percent": s.memory,
            "memory_used_gb": round(s.memory_used_gb, 2), "memory_total_gb": round(s.memory_total_gb, 2),
            "disk_percent": round(s.disk, 2), "disk_free_gb": round(s.disk_free_gb, 2),
            "network_received_mb": round(s.received_mb, 2), "network_sent_mb": round(s.sent_mb, 2),
            "battery_percent": s.battery, "charging": s.charging, "alerts": s.alerts,
            "top_processes": [{"name": name, "cpu": cpu, "memory": mem} for name, cpu, mem in s.processes],
        }
        notebook = {
            "cells": [
                {"cell_type": "markdown", "metadata": {}, "source": [
                    "# Informe de System Doctor\\n", "Medición local exportada desde la aplicación. "
                    "Ejecuta y modifica las celdas para profundizar el diagnóstico."
                ]},
                {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
                 "source": ["import json\\n", f"snapshot = {json.dumps(data, ensure_ascii=False, indent=2)}\\n", "snapshot"]},
                {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
                 "source": ["# Procesos relevantes capturados por System Doctor\\n", "for proceso in snapshot['top_processes']:\\n", "    print(f\"{proceso['name']}: CPU {proceso['cpu']:.1f}% | RAM {proceso['memory']:.1f}%\")"]},
                {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
                 "source": ["# Análisis adicional en vivo (requiere psutil)\\n", "import psutil\\n", "psutil.virtual_memory()._asdict()"]},
            ],
            "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                         "language_info": {"name": "python", "version": platform.python_version()}},
            "nbformat": 4, "nbformat_minor": 5,
        }
        notebook_path.write_text(json.dumps(notebook, ensure_ascii=False, indent=2), encoding="utf-8")
        scripts = Path(os.environ.get("APPDATA", "")) / "Python" / "Python314" / "Scripts"
        launcher = scripts / "jupyter-lab.exe"
        command = [str(launcher), str(notebook_path)] if launcher.exists() else ["jupyter-lab", str(notebook_path)]
        try:
            subprocess.Popen(command, cwd=destination)
            messagebox.showinfo("JupyterLab", f"Se creó el notebook de diagnóstico:\n{notebook_path}\n\nJupyterLab se abrirá en tu navegador.")
        except OSError as error:
            messagebox.showerror("No se pudo iniciar JupyterLab", f"El notebook fue creado en:\n{notebook_path}\n\nError: {error}")

    def show_diagnostic_image(self) -> None:
        """Muestra una imagen diagnóstica generada con las métricas actuales."""
        if not self.snapshot:
            self.refresh()
        if not self.snapshot:
            return
        s = self.snapshot
        score = round(max(0, 100 - (s.cpu * .25 + s.memory * .35 + s.disk * .25)))
        if score >= 75:
            state, accent, subtitle = "ESTADO SALUDABLE", "#22c55e", "El sistema no presenta señales críticas en esta medición."
        elif score >= 50:
            state, accent, subtitle = "REQUIERE ATENCIÓN", "#f59e0b", "Hay indicadores que conviene revisar para prevenir lentitud."
        else:
            state, accent, subtitle = "ESTADO CRÍTICO", "#ef4444", "Se detectó una carga elevada que puede afectar al dispositivo."

        dialog = tk.Toplevel(self)
        dialog.title("Imagen de diagnóstico general")
        dialog.configure(bg="#0b1220")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()
        canvas = tk.Canvas(dialog, width=700, height=500, bg="#0b1220", highlightthickness=0)
        canvas.pack(padx=18, pady=18)

        canvas.create_rectangle(0, 0, 700, 500, fill="#111827", outline="")
        canvas.create_rectangle(0, 0, 12, 500, fill=accent, outline="")
        canvas.create_text(42, 45, anchor="w", text="SYSTEM DOCTOR", fill="#93c5fd", font=("Segoe UI Semibold", 13))
        canvas.create_text(42, 88, anchor="w", text="Diagnóstico general del dispositivo", fill="#f9fafb", font=("Segoe UI Semibold", 24))
        canvas.create_oval(502, 38, 650, 186, fill="#1f2937", outline=accent, width=5)
        canvas.create_text(576, 93, text=str(score), fill="#f9fafb", font=("Segoe UI Semibold", 38))
        canvas.create_text(576, 133, text="SALUD / 100", fill="#9ca3af", font=("Segoe UI", 10))
        canvas.create_text(42, 130, anchor="w", text=state, fill=accent, font=("Segoe UI Semibold", 15))
        canvas.create_text(42, 158, anchor="w", text=subtitle, fill="#cbd5e1", font=("Segoe UI", 11))

        measures = [("CPU", s.cpu, f"{s.cpu:.0f}%"), ("MEMORIA", s.memory, f"{s.memory:.0f}%"),
                    ("DISCO", s.disk, f"{s.disk:.0f}%")]
        if s.battery is not None:
            measures.append(("BATERÍA", s.battery, f"{s.battery:.0f}%"))
        y = 220
        for label, value, text in measures:
            canvas.create_text(42, y, anchor="w", text=label, fill="#dbeafe", font=("Segoe UI Semibold", 11))
            canvas.create_text(646, y, anchor="e", text=text, fill="#f9fafb", font=("Segoe UI Semibold", 11))
            canvas.create_rectangle(42, y + 17, 646, y + 34, fill="#334155", outline="")
            bar_color = "#22c55e" if value < 70 else "#f59e0b" if value < 85 else "#ef4444"
            canvas.create_rectangle(42, y + 17, 42 + 6.04 * min(value, 100), y + 34, fill=bar_color, outline="")
            y += 58
        alert = s.alerts[0] if s.alerts else "Sin alertas disponibles."
        canvas.create_text(42, 468, anchor="w", text=f"Diagnóstico: {alert}", fill="#cbd5e1", font=("Segoe UI", 10), width=600)

    @staticmethod
    def _write(box: scrolledtext.ScrolledText, text: str) -> None:
        box.configure(state="normal")
        box.delete("1.0", "end")
        box.insert("1.0", text)
        box.configure(state="disabled")

    def refresh(self) -> None:
        try:
            self.snapshot = collect_snapshot()
            s = self.snapshot
            self.metric_labels["cpu"].configure(text=f"{s.cpu:.0f}%")
            self.metric_labels["cpu_detail"].configure(text=f"{psutil.cpu_count(logical=True)} hilos lógicos")
            self.metric_labels["ram"].configure(text=f"{s.memory:.0f}%")
            self.metric_labels["ram_detail"].configure(text=f"{s.memory_used_gb:.1f} de {s.memory_total_gb:.1f} GB")
            self.metric_labels["disk"].configure(text=f"{s.disk:.0f}%")
            self.metric_labels["disk_detail"].configure(text=f"{s.disk_free_gb:.1f} GB libres")
            battery = "No disponible" if s.battery is None else f"{s.battery:.0f}%"
            battery_detail = "Equipo de escritorio" if s.battery is None else ("Cargando" if s.charging else "En batería")
            self.metric_labels["battery"].configure(text=battery)
            self.metric_labels["battery_detail"].configure(text=battery_detail)
            process_text = "\n".join(f"• {name}: CPU {cpu:.1f}% · RAM {mem:.1f}%" for name, cpu, mem in s.processes)
            report = "ESTADO DETECTADO\n" + "\n".join(f"• {alert}" for alert in s.alerts)
            report += "\n\nPROCESOS CON MAYOR IMPACTO\n" + (process_text or "No se pudieron leer procesos.")
            report += f"\n\nRED ACUMULADA\n• Descargado: {s.received_mb:.1f} MB\n• Enviado: {s.sent_mb:.1f} MB"
            self._write(self.analysis, report)
            self.status.configure(text=f"Actualizado {time.strftime('%H:%M:%S')} · {platform.system()} {platform.release()}")
        except Exception as error:
            self.status.configure(text="No se pudo completar el análisis")
            self._write(self.analysis, f"Error al leer el sistema: {error}")

    def answer(self) -> None:
        if not self.snapshot:
            self.refresh()
        if not self.snapshot:
            return
        query = self.question.get().strip().lower()
        s = self.snapshot
        issues: list[str] = []
        advice: list[str] = []
        if any(word in query for word in ("lento", "lentitud", "rendimiento", "traba", "congela")):
            if s.cpu >= 70: issues.append(f"La CPU está en {s.cpu:.0f}%, un valor que puede explicar la lentitud.")
            if s.memory >= 75: issues.append(f"La RAM está en {s.memory:.0f}%; Windows puede estar usando paginación en disco.")
            if not issues: issues.append("No hay saturación clara en esta muestra. El problema podría ser intermitente, de inicio, controladores o una aplicación puntual.")
            advice.extend(["Cierra o reinicia los procesos de mayor consumo que no necesites.", "Revisa qué programas se inician con Windows desde Administrador de tareas > Aplicaciones de inicio."])
        if any(word in query for word in ("memoria", "ram")):
            issues.append(f"Uso de memoria actual: {s.memory_used_gb:.1f} GB de {s.memory_total_gb:.1f} GB ({s.memory:.0f}%).")
            advice.append("Si se mantiene por encima de 85%, identifica procesos con RAM alta y cierra pestañas o aplicaciones innecesarias.")
        if any(word in query for word in ("disco", "espacio", "almacenamiento")):
            issues.append(f"La unidad del sistema tiene {s.disk_free_gb:.1f} GB libres y está al {s.disk:.0f}% de uso.")
            advice.append("Conserva al menos 15–20% libre; usa Liberador de espacio y desinstala software que no uses.")
        if any(word in query for word in ("cpu", "calienta", "temperatura", "ventilador")):
            issues.append(f"Uso de CPU actual: {s.cpu:.0f}%.")
            advice.append("Si el valor permanece alto sin tareas exigentes, revisa malware, actualizaciones en segundo plano y polvo/ventilación.")
        if any(word in query for word in ("batería", "bateria")):
            if s.battery is None: issues.append("No se detectó batería; probablemente es un equipo de escritorio.")
            else: issues.append(f"Batería al {s.battery:.0f}% ({'cargando' if s.charging else 'sin cargar'}).")
            advice.append("Para evaluar desgaste real se necesita un informe de batería de Windows y varios ciclos de carga.")
        if not issues:
            issues = ["Diagnóstico general: " + alert for alert in s.alerts]
            advice = ["Describe el síntoma (lentitud, reinicios, red, batería o error) para una evaluación más precisa.",
                      "Esta aplicación analiza el estado presente; una sola lectura no confirma una falla de hardware."]
        top = ", ".join(name for name, _, _ in s.processes[:3]) or "sin datos"
        response = "DIAGNÓSTICO CONTEXTUAL\n\n" + "\n".join(f"• {item}" for item in issues)
        response += "\n\nACCIONES RECOMENDADAS\n" + "\n".join(f"{index + 1}. {item}" for index, item in enumerate(advice))
        response += f"\n\nProcesos a observar en esta lectura: {top}.\n\nNota: el análisis es orientativo; ante reinicios, pantallas azules, ruidos inusuales o pérdida de datos, respalda tu información y consulta a un técnico."
        self._write(self.response, response)


if __name__ == "__main__":
    SystemDoctor().mainloop()
