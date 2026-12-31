from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog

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
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        window_width = min(1280, max(900, screen_width - 80))
        window_height = min(900, max(700, screen_height - 100))
        self.root.geometry(f"{window_width}x{window_height}+20+20")
        self.root.minsize(min(1120, window_width), min(760, window_height))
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
        main.columnconfigure(0, weight=0)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        left = ttk.LabelFrame(main, text="Environmental Inputs (0-100 index)", padding=12)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        if self.df is not None and len(self.df) > 0:
            site_bar = ttk.Frame(left)
            site_bar.pack(fill="x", pady=(0, 10))
            ttk.Label(site_bar, text="Load prepared site:").pack(anchor="w")
            options = [f"{i}: {r['region']} ({r['season']})" for i, r in self.df.iterrows()]
            self.site_cb = ttk.Combobox(site_bar, values=options, state="readonly", width=34)
            self.site_cb.pack(fill="x", pady=(3, 0))
            self.site_cb.bind("<<ComboboxSelected>>", self._on_site_select)

        for name in self.cfg["inputs"]:
            row = ttk.Frame(left)
            row.pack(fill="x", pady=3)
            label = name.replace("_", " ").title().replace("Aqi", "AQI")
            ttk.Label(row, text=label, width=23, anchor="w").pack(side="left")
            var = tk.DoubleVar(value=50.0)
            scale = ttk.Scale(row, from_=0, to=100, variable=var, orient="horizontal", length=170)
            scale.pack(side="left", padx=6, fill="x", expand=True)
            lbl = ttk.Label(row, text="50.0", width=5)
            lbl.pack(side="left")
            var.trace_add(
                "write",
                lambda *_, v=var, l=lbl: self._on_input_changed(v, l),
            )
            self.sliders[name] = var
            self.labels[name] = lbl

        scenario_frame = ttk.Frame(left)
        scenario_frame.pack(fill="x", pady=(12, 0))
        ttk.Label(scenario_frame, text="Preset scenarios").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4)
        )
        scenario_frame.columnconfigure(0, weight=1)
        scenario_frame.columnconfigure(1, weight=1)
        for index, name in enumerate(get_demo_scenarios(self.cfg)):
            ttk.Button(
                scenario_frame,
                text=name,
                command=lambda scenario_name=name:
                self.load_scenario(scenario_name),
            ).grid(row=1 + index // 2, column=index % 2, sticky="ew", padx=2, pady=2)

        ttk.Button(left, text="Evaluate Risk", command=self.evaluate).pack(
            fill="x", pady=(12, 0)
        )
        ttk.Button(left, text="Export Evaluation Report", command=self.export_report).pack(
            fill="x", pady=(6, 0)
        )

        right = ttk.Frame(main)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(3, weight=1)

        self.result_lbl = ttk.Label(
            right,
            text="Ecological Risk: --/100  |  Action Priority: --/100",
            font=("Segoe UI", 12, "bold"),
        )
        self.result_lbl.pack(anchor="w", pady=(2, 10))

        explanation = ttk.LabelFrame(
            right, text="Why this result? | Strongest activated rules", padding=10
        )
        explanation.pack(fill="x", pady=(0, 8))
        rule_body = ttk.Frame(explanation)
        rule_body.pack(fill="x")
        self.rule_text = tk.Text(
            rule_body,
            height=7,
            width=78,
            wrap="word",
            state="disabled",
            font=("Segoe UI", 9),
            padx=6,
            pady=6,
        )
        rule_scroll = ttk.Scrollbar(rule_body, orient="vertical", command=self.rule_text.yview)
        self.rule_text.configure(yscrollcommand=rule_scroll.set)
        self.rule_text.pack(side="left", fill="both", expand=True)
        rule_scroll.pack(side="right", fill="y")

        sensitivity = ttk.LabelFrame(
            right,
            text="Sensitivity | Effect of changing one input by 10 points",
            padding=10,
        )
        sensitivity.pack(fill="x", pady=(0, 8))
        sensitivity_body = ttk.Frame(sensitivity)
        sensitivity_body.pack(fill="x")
        self.sensitivity_text = tk.Text(
            sensitivity_body,
            height=5,
            width=78,
            wrap="word",
            state="disabled",
            font=("Segoe UI", 9),
            padx=6,
            pady=6,
        )
        sensitivity_scroll = ttk.Scrollbar(
            sensitivity_body, orient="vertical", command=self.sensitivity_text.yview
        )
        self.sensitivity_text.configure(yscrollcommand=sensitivity_scroll.set)
        self.sensitivity_text.pack(side="left", fill="both", expand=True)
        sensitivity_scroll.pack(side="right", fill="y")

        self.fig = Figure(figsize=(6.0, 4.8), dpi=100)
        self.ax_risk = self.fig.add_subplot(211)
        self.ax_action = self.fig.add_subplot(212)
        self.canvas = FigureCanvasTkAgg(self.fig, master=right)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        self.status_lbl = ttk.Label(right, text="Ready.", anchor="w", wraplength=900)
        self.status_lbl.pack(fill="x", pady=(5, 0))

    def _set_status(self, message):
        self.status_lbl.config(text=message)

    def _on_input_changed(self, variable, label):
        label.config(text=f"{variable.get():.1f}")
        if hasattr(self, "status_lbl"):
            self._set_status("Inputs changed — select Evaluate Risk to refresh results.")

    def _on_site_select(self, _event):
        idx = self.site_cb.current()
        if idx >= 0:
            self.load_site_row(idx)
        else:
            self._set_status("Select a prepared site, or adjust the inputs manually.")

    def load_site_row(self, idx):
        if self.df is None or idx < 0 or idx >= len(self.df):
            self._set_status("That prepared-site selection is unavailable.")
            return
        try:
            row = self.df.iloc[idx]
            self.site_cb.current(idx)
            self.current_site_name = f"{row['region']} ({row['season']})"
            for name in self.cfg["inputs"]:
                self.sliders[name].set(float(row[name]))
            self._set_status(f"Loaded prepared site: {self.current_site_name}")
            self.evaluate()
        except (KeyError, TypeError, ValueError, IndexError) as exc:
            self._set_status(f"Could not load prepared site: {exc}")

    def load_scenario(self, scenario_name):
        scenarios = get_demo_scenarios(self.cfg)
        if scenario_name not in scenarios:
            self._set_status(f"Unknown preset scenario: {scenario_name}")
            return
        scenario = scenarios[scenario_name]
        self.current_site_name = scenario_name
        if hasattr(self, "site_cb"):
            self.site_cb.set("")
        for name, value in scenario.items():
            self.sliders[name].set(value)
        self._set_status(f"Loaded preset scenario: {scenario_name}")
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
            self._set_status("Report export canceled.")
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
            self._set_status(f"Report exported: {report_path}")
        except Exception as exc:
            self._set_status(f"Report export failed: {exc}")

    def evaluate(self):
        values = {name: self.sliders[name].get() for name in self.cfg["inputs"]}
        try:
            risk, action = evaluate_site(
                values, self.cfg, self.antecedents, self.consequents, self.system
            )
        except Exception as exc:
            self.result_lbl.config(text="Evaluation failed — previous scores are not current.")
            self._set_status(f"Validation / inference error: {exc}")
            return

        if action < 40:
            action_text = "Monitor"
        elif action < 70:
            action_text = "Targeted Conservation"
        else:
            action_text = "Emergency Intervention"

        try:
            activations = get_rule_activations(
                values, self.cfg, self.antecedents, limit=5
            )
            sensitivity = analyze_sensitivity(
                values, self.cfg, self.antecedents, self.consequents, self.system
            )
        except Exception as exc:
            self.result_lbl.config(text="Evaluation details failed — results are not current.")
            self._set_status(f"Evaluation details error: {exc}")
            return

        self.result_lbl.config(
            text=f"Ecological Risk: {risk:.1f}/100  |  Action: {action:.1f}/100 ({action_text})"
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
                    f"{conditions}  -> risk: {item['risk'].title()}, "
                    f"action: {item['action'].replace('_', ' ').title()}"
                )
            explanation_text = "\n".join(lines)
        else:
            explanation_text = "No rule is strongly activated at the current input values."

        self.rule_text.config(state="normal")
        self.rule_text.delete("1.0", "end")
        self.rule_text.insert("1.0", explanation_text)
        self.rule_text.config(state="disabled")

        ranked_changes = sorted(
            sensitivity["changes"],
            key=lambda item: abs(item["risk_delta"]) + abs(item["action_delta"]),
            reverse=True,
        )
        sensitivity_lines = []
        for item in ranked_changes[:5]:
            sensitivity_lines.append(
                f"{item['input'].replace('_', ' ').title()} {item['direction']} "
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
        risk_colors = {"low": "#0072B2", "moderate": "#E69F00", "high": "#D55E00"}
        self.ax_risk.clear()
        for label, term in self.consequents["ecological_risk"].terms.items():
            self.ax_risk.plot(
                x,
                term.mf,
                color=risk_colors.get(label, "#555555"),
                linewidth=2.2,
                label=label.replace("_", " ").title(),
            )
        self.ax_risk.axvline(
            risk, color="black", linestyle="--", linewidth=2, label=f"Score: {risk:.2f}"
        )
        self.ax_risk.set_title("Ecological Risk Score")
        self.ax_risk.set_xlabel("Score (0-100)")
        self.ax_risk.set_ylabel("Membership degree")
        self.ax_risk.set_ylim(-0.04, 1.12)
        self.ax_risk.grid(axis="y", alpha=0.2)
        self.ax_risk.tick_params(labelsize=9)
        self.ax_risk.legend(loc="upper left", ncol=2, fontsize=9)

        action_colors = {
            "monitor": "#0072B2",
            "targeted_conservation": "#E69F00",
            "emergency_intervention": "#D55E00",
        }
        self.ax_action.clear()
        for label, term in self.consequents["recommended_action"].terms.items():
            self.ax_action.plot(
                x,
                term.mf,
                color=action_colors.get(label, "#555555"),
                linewidth=2.2,
                label=label.replace("_", " ").title(),
            )
        self.ax_action.axvline(
            action, color="black", linestyle="--", linewidth=2, label=f"Score: {action:.2f}"
        )
        self.ax_action.set_title("Recommended Action Priority")
        self.ax_action.set_xlabel("Priority score (0-100)")
        self.ax_action.set_ylabel("Membership degree")
        self.ax_action.set_ylim(-0.04, 1.12)
        self.ax_action.grid(axis="y", alpha=0.2)
        self.ax_action.tick_params(labelsize=9)
        self.ax_action.legend(loc="upper left", ncol=2, fontsize=9)

        self.fig.tight_layout()
        self.canvas.draw()
        self._set_status(f"Evaluation updated: {self.current_site_name}")
        self.fig.savefig(
            OUTPUT_DIR / "gui_evaluation.png",
            dpi=250,
            bbox_inches="tight",
        )


if __name__ == "__main__":
    root = tk.Tk()
    EcoFuzzyGUI(root)
    root.mainloop()