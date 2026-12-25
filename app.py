import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from fuzzy_engine import (
    analyze_sensitivity,
    load_config,
    build_fuzzy_system,
    evaluate_site,
    export_evaluation_report,
    get_demo_scenarios,
    get_rule_activations,
)

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)


class EcoFuzzyGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Tunisia Ecological Risk DSS")
        self.current_site_name = "Custom Environmental Scenario"

        self.cfg = load_config(BASE_DIR / "config" / "fuzzy_config.json")
        self.antecedents, self.consequents, self.system = build_fuzzy_system(self.cfg)

        csv_path = OUTPUT_DIR / "clean_tunisia_sites.csv"
        self.df = pd.read_csv(csv_path) if csv_path.exists() else None

        self.sliders = {}
        self.labels = {}
        self._build_ui()

        if self.df is not None and len(self.df) > 0:
            self.load_site_row(0)
        else:
            self.evaluate()

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill="both", expand=True)

        left = ttk.LabelFrame(main, text="Tunisia Environmental Inputs (0-100)", padding=10)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        if self.df is not None and len(self.df) > 0:
            site_bar = ttk.Frame(left)
            site_bar.pack(fill="x", pady=(0, 8))
            ttk.Label(site_bar, text="Site:").pack(side="left")
            options = [f"{i}: {r['region']} ({r['season']})" for i, r in self.df.iterrows()]
            self.site_cb = ttk.Combobox(site_bar, values=options, state="readonly", width=30)
            self.site_cb.pack(side="left", padx=6)
            self.site_cb.bind("<<ComboboxSelected>>", self._on_site_select)

        for name in self.cfg["inputs"]:
            row = ttk.Frame(left)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=name.replace("_", " ").title(), width=22).pack(side="left")
            var = tk.DoubleVar(value=50.0)
            scale = ttk.Scale(row, from_=0, to=100, variable=var, orient="horizontal", length=150)
            scale.pack(side="left", padx=4)
            lbl = ttk.Label(row, text="50.0", width=5)
            lbl.pack(side="left")
            var.trace_add("write", lambda *_, v=var, l=lbl: l.config(text=f"{v.get():.1f}"))
            self.sliders[name] = var
            self.labels[name] = lbl

        scenario_frame = ttk.Frame(left)
        scenario_frame.pack(fill="x", pady=(8, 0))
        ttk.Label(scenario_frame, text="Demo scenarios:").pack(anchor="w")
        for name in get_demo_scenarios(self.cfg):
            ttk.Button(
                scenario_frame,
                text=name,
                command=lambda scenario_name=name:
                self.load_scenario(scenario_name),
            ).pack(fill="x", pady=1)

        ttk.Button(left, text="Evaluate Risk", command=self.evaluate).pack(fill="x", pady=(10, 0))
        ttk.Button(left, text="Export Evaluation Report", command=self.export_report).pack(fill="x", pady=(6, 0))

        right = ttk.Frame(main)
        right.grid(row=0, column=1, sticky="nsew")

        self.result_lbl = ttk.Label(right, text="Risk: -- | Action: --", font=("Segoe UI", 11, "bold"))
        self.result_lbl.pack(anchor="w", pady=(0, 6))

        explanation = ttk.LabelFrame(right, text="Strongest Activated Rules", padding=6)
        explanation.pack(fill="x", pady=(0, 6))
        self.rule_text = tk.Text(
            explanation,
            height=7,
            width=78,
            wrap="word",
            state="disabled",
            font=("Segoe UI", 9),
        )
        self.rule_text.pack(fill="x")

        sensitivity = ttk.LabelFrame(right, text="Sensitivity Analysis (+/-10)", padding=6)
        sensitivity.pack(fill="x", pady=(0, 6))
        self.sensitivity_text = tk.Text(
            sensitivity,
            height=5,
            width=78,
            wrap="word",
            state="disabled",
            font=("Segoe UI", 9),
        )
        self.sensitivity_text.pack(fill="x")

        self.fig = Figure(figsize=(6.0, 4.8), dpi=100)
        self.ax_risk = self.fig.add_subplot(211)
        self.ax_action = self.fig.add_subplot(212)
        self.canvas = FigureCanvasTkAgg(self.fig, master=right)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def _on_site_select(self, _event):
        idx = self.site_cb.current()
        if idx >= 0:
            self.load_site_row(idx)

    def load_site_row(self, idx):
        row = self.df.iloc[idx]
        self.site_cb.current(idx)
        self.current_site_name = f"{row['region']} ({row['season']})"
        for name in self.cfg["inputs"]:
            self.sliders[name].set(float(row[name]))
        self.evaluate()

    def load_scenario(self, scenario_name):
        scenario = get_demo_scenarios(self.cfg)[scenario_name]
        self.current_site_name = scenario_name
        for name, value in scenario.items():
            self.sliders[name].set(value)
        self.evaluate()

    def export_report(self):
        values = {name: self.sliders[name].get() for name in self.cfg["inputs"]}
        path = filedialog.asksaveasfilename(
            title="Export Evaluation Report",
            defaultextension=".txt",
            initialdir=str(OUTPUT_DIR),
            initialfile="evaluation_report.txt",
            filetypes=[("Text report", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            report_path = export_evaluation_report(
                path,
                values,
                self.cfg,
                self.antecedents,
                self.consequents,
                self.system,
                getattr(self, "current_site_name", "Custom Environmental Scenario"),
            )
            messagebox.showinfo(
                "Report Exported",
                f"Evaluation report saved to:\n{report_path}",
            )
        except Exception as exc:
            messagebox.showerror("Report Export Error", str(exc))

    def evaluate(self):
        values = {name: self.sliders[name].get() for name in self.cfg["inputs"]}
        try:
            risk, action = evaluate_site(
                values, self.cfg, self.antecedents, self.consequents, self.system
            )
        except Exception as exc:
            messagebox.showerror("Validation / Inference Error", str(exc))
            return

        if action < 40:
            action_text = "Monitor"
        elif action < 70:
            action_text = "Targeted Conservation"
        else:
            action_text = "Emergency Intervention"

        self.result_lbl.config(
            text=f"Ecological Risk: {risk:.1f}/100  |  Action: {action:.1f}/100 ({action_text})"
        )

        activations = get_rule_activations(
            values, self.cfg, self.antecedents, limit=5
        )
        if activations:
            lines = []
            for item in activations:
                conditions = " AND ".join(
                    f"{name.replace('_', ' ')} = {term}"
                    for name, term, _ in item["conditions"]
                )
                lines.append(
                    f"R{item['rule_number']}  strength {item['activation']:.2f}  "
                    f"{conditions}  -> risk: {item['risk']}, action: {item['action']}"
                )
            explanation_text = "\n".join(lines)
        else:
            explanation_text = "No rule is strongly activated at the current input values."

        self.rule_text.config(state="normal")
        self.rule_text.delete("1.0", "end")
        self.rule_text.insert("1.0", explanation_text)
        self.rule_text.config(state="disabled")

        sensitivity = analyze_sensitivity(
            values, self.cfg, self.antecedents, self.consequents, self.system
        )
        ranked_changes = sorted(
            sensitivity["changes"],
            key=lambda item: abs(item["risk_delta"]) + abs(item["action_delta"]),
            reverse=True,
        )
        sensitivity_lines = []
        for item in ranked_changes[:5]:
            sensitivity_lines.append(
                f"{item['input'].replace('_', ' ')} {item['direction']} "
                f"to {item['candidate_value']:.0f}: "
                f"risk {item['risk_delta']:+.2f}, "
                f"action {item['action_delta']:+.2f}"
            )

        self.sensitivity_text.config(state="normal")
        self.sensitivity_text.delete("1.0", "end")
        self.sensitivity_text.insert(
            "1.0",
            "\n".join(sensitivity_lines)
            if sensitivity_lines
            else "Sensitivity data unavailable at this boundary.",
        )
        self.sensitivity_text.config(state="disabled")

        x = self.consequents["ecological_risk"].universe
        self.ax_risk.clear()
        for label, term in self.consequents["ecological_risk"].terms.items():
            self.ax_risk.plot(x, term.mf, label=label)
        self.ax_risk.axvline(risk, color="black", linestyle="--", linewidth=2)
        self.ax_risk.set_title("Global Ecological Risk (Tunisia)")
        self.ax_risk.legend(loc="upper left")

        self.ax_action.clear()
        for label, term in self.consequents["recommended_action"].terms.items():
            self.ax_action.plot(x, term.mf, label=label)
        self.ax_action.axvline(action, color="black", linestyle="--", linewidth=2)
        self.ax_action.set_title("Recommended Action Priority")
        self.ax_action.legend(loc="upper left")

        self.fig.tight_layout()
        self.canvas.draw()
        self.fig.savefig(OUTPUT_DIR / "gui_evaluation.png", dpi=150)


if __name__ == "__main__":
    root = tk.Tk()
    EcoFuzzyGUI(root)
    root.mainloop()