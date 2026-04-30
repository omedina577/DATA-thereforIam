"""
Tkinter desktop demo for the Scientific Research Assistant.

Features:
- local source management
- scholarly search results + details
- visuals tab with inline image display
- workspace save/load/delete
- exports and research packs
- manual index rebuild with progress
- free scientific visual search first
- AI diagram fallback only when no suitable free visual is found
"""

import shutil
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk, simpledialog

from PIL import Image, ImageTk

from app.config import DATA_DIR, MAX_SOURCE_DOCUMENTS
from app.research_agent import ScientificResearchAssistant
from app.source_ingest import add_source_from_url, add_source_from_identifier
from app.evaluation.harness import EvaluationHarness
from app.evaluation.regression import evaluate_regressions
from app.evaluation.storage import save_eval_run
from app.evaluation.dashboard import render_eval_dashboard
from app.scholarly_search import search_scholarly_articles
from app.report_export import (
    ensure_export_dir,
    export_latest_response,
    export_research_plan,
    export_literature_map,
    build_research_pack,
)
from app.workspace_manager import (
    ensure_workspace_dir,
    list_workspaces,
    load_workspace,
    save_workspace,
    delete_workspace,
    result_to_dict,
)
from app.visual_search import (
    save_scholarly_source_bar_chart,
    save_scholarly_year_pie_chart,
    search_wikimedia_images,
    download_image_for_ui,
)
from app.visual_generation import generate_scientific_diagram
from app.scientific_figures import search_scientific_article_figures
from app.config import DEMO_MODE
from app.ui_theme import apply_ttk_theme, style_text_widget, style_listbox
from app.config import DEMO_MODE
from app.pdf_export import export_text_to_pdf



SUPPORTED_FILE_TYPES = {".pdf", ".epub", ".txt", ".md"}
SESSION_SEPARATOR = "\n" + "_" * 100 + "\n"


class ScientificAssistantDemo(tk.Tk):
    def __init__(self) -> None:
        super().__init__()

        self.title("Scientific Research Assistant")
        self.geometry("1380x860")
        self.minsize(1100, 740)

        self.use_dark_mode = False
        self.colors = apply_ttk_theme(self, use_dark=self.use_dark_mode)

        self.assistant = None
        self.latest_scholarly_results = []
        self.auto_search_scholarly = tk.BooleanVar(value=True)
        self.latest_scholarly_query = ""

        self.latest_query = ""
        self.latest_route = ""
        self.latest_result = None
        self.latest_literature_map = None
        self.latest_research_plan = None
        self.latest_pack_dir = None

        self.latest_image_results = []
        self.current_visual_photo = None
        self.current_visual_path = None

        self._build_layout()
        if DEMO_MODE:
            self.after(400, self.load_demo_state)
        self.refresh_source_list()
        self.refresh_workspace_list()
        self.write_output("UI ready. Assistant will load when needed.\n")

    # ------------------------------------------------------------------
    # UI BUILD
    # ------------------------------------------------------------------
    def _build_layout(self) -> None:
        self.columnconfigure(0, weight=0, minsize=250)  # sidebar
        self.columnconfigure(1, weight=1, minsize=560)  # content
        self.columnconfigure(2, weight=1, minsize=360)  # detail pane
        self.rowconfigure(0, weight=1)

        # LEFT PANEL
        left_frame = ttk.Frame(self, padding=16, style="Sidebar.TFrame")
        left_frame.grid(row=0, column=0, sticky="nsew")
        left_frame.columnconfigure(0, weight=1)
        left_frame.rowconfigure(17, weight=1)

        ttk.Label(
            left_frame,
            text="Source & Workspace Controls",
            font=("Helvetica", 14, "bold"),
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        ttk.Button(left_frame, text="Add Local Files", command=self.add_local_files).grid(row=1, column=0, sticky="ew", pady=4)
        ttk.Button(left_frame, text="Add URL", command=self.add_url_source).grid(row=2, column=0, sticky="ew", pady=4)
        ttk.Button(left_frame, text="Add DOI", command=self.add_doi_source).grid(row=3, column=0, sticky="ew", pady=4)
        ttk.Button(left_frame, text="Add PMID", command=self.add_pmid_source).grid(row=4, column=0, sticky="ew", pady=4)
        ttk.Button(
            left_frame,
            text="Reload Assistant",
            command=lambda: threading.Thread(target=self.refresh_assistant, daemon=True).start(),
        ).grid(row=5, column=0, sticky="ew", pady=4)
        ttk.Button(left_frame, text="Build / Rebuild Index", command=self.build_index_manually).grid(row=6, column=0, sticky="ew", pady=(4, 8))

        self.status_label = ttk.Label(left_frame, text="Status: Idle")
        self.status_label.grid(row=7, column=0, sticky="w")

        self.eta_label = ttk.Label(left_frame, text="ETA: --")
        self.eta_label.grid(row=8, column=0, sticky="w")

        self.progress_bar = ttk.Progressbar(left_frame, orient="horizontal", mode="determinate", maximum=100)
        self.progress_bar.grid(row=9, column=0, sticky="ew", pady=(4, 8))

        ttk.Checkbutton(
            left_frame,
            text="Auto-search 5 scholarly articles on Ask",
            variable=self.auto_search_scholarly,
        ).grid(row=10, column=0, sticky="w", pady=(0, 8))

        ttk.Button(left_frame, text="Open Exports Folder", command=self.open_exports_folder).grid(row=11, column=0, sticky="ew", pady=2)
        ttk.Button(left_frame, text="Open Latest Pack", command=self.open_latest_pack).grid(row=12, column=0, sticky="ew", pady=(2, 8))

        ttk.Label(left_frame, text="Workspaces", font=("Helvetica", 12, "bold")).grid(
            row=13, column=0, sticky="w", pady=(4, 4)
        )

        workspace_button_frame = ttk.Frame(left_frame)
        workspace_button_frame.grid(row=14, column=0, sticky="ew", pady=(0, 6))
        for i in range(3):
            workspace_button_frame.columnconfigure(i, weight=1)

        ttk.Button(workspace_button_frame, text="Save", command=self.save_workspace_ui).grid(row=0, column=0, sticky="ew", padx=(0, 3))
        ttk.Button(workspace_button_frame, text="Load", command=self.load_selected_workspace_ui).grid(row=0, column=1, sticky="ew", padx=3)
        ttk.Button(workspace_button_frame, text="Delete", command=self.delete_selected_workspace_ui).grid(row=0, column=2, sticky="ew", padx=(3, 0))

        self.workspace_listbox = tk.Listbox(left_frame, height=5)
        self.workspace_listbox.grid(row=15, column=0, sticky="ew", pady=(0, 8))

        ttk.Label(left_frame, text="Local Sources", font=("Helvetica", 12, "bold")).grid(
            row=16, column=0, sticky="w", pady=(2, 4)
        )

        local_sources_frame = ttk.Frame(left_frame)
        local_sources_frame.grid(row=17, column=0, sticky="nsew")
        local_sources_frame.columnconfigure(0, weight=1)
        local_sources_frame.rowconfigure(0, weight=1)

        self.source_listbox = tk.Listbox(local_sources_frame, selectmode=tk.EXTENDED)
        self.source_listbox.grid(row=0, column=0, sticky="nsew")

        local_scroll = ttk.Scrollbar(local_sources_frame, orient="vertical", command=self.source_listbox.yview)
        local_scroll.grid(row=0, column=1, sticky="ns")
        self.source_listbox.configure(yscrollcommand=local_scroll.set)

        ttk.Button(
            local_sources_frame,
            text="Delete Selected Sources",
            command=self.remove_selected_local_sources,
        ).grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))

        # CENTER PANEL
        center_frame = ttk.Frame(self, padding=16, style="Panel.TFrame")
        center_frame.grid(row=0, column=1, sticky="nsew")
        center_frame.rowconfigure(1, weight=1)
        center_frame.columnconfigure(0, weight=1)

        ttk.Label(center_frame, text="Assistant Output", font=("Helvetica", 14, "bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )

        self.output_text = tk.Text(center_frame, wrap="word")
        self.output_text.grid(row=1, column=0, sticky="nsew")

        output_scroll = ttk.Scrollbar(center_frame, orient="vertical", command=self.output_text.yview)
        output_scroll.grid(row=1, column=1, sticky="ns")
        self.output_text.configure(yscrollcommand=output_scroll.set)

        input_frame = ttk.Frame(center_frame)
        input_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        input_frame.columnconfigure(0, weight=1)

        self.input_entry = tk.Text(input_frame, height=4, wrap="word")
        self.input_entry.grid(row=0, column=0, sticky="ew")

        ttk.Button(input_frame, text="Ask", command=self.ask_assistant).grid(row=0, column=1, padx=(8, 0))

        action_frame = ttk.Frame(center_frame)
        action_frame.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        for i in range(3):
            action_frame.columnconfigure(i, weight=1)

        ttk.Button(action_frame, text="Follow-Ups", command=self.run_followups).grid(row=0, column=0, sticky="ew", padx=3, pady=3)
        ttk.Button(action_frame, text="Research Plan", command=self.run_plan).grid(row=0, column=1, sticky="ew", padx=3, pady=3)
        ttk.Button(action_frame, text="Literature Map", command=self.run_literature_map).grid(row=0, column=2, sticky="ew", padx=3, pady=3)
        ttk.Button(action_frame, text="Evaluation", command=self.run_evaluation).grid(row=1, column=0, sticky="ew", padx=3, pady=3)
        ttk.Button(action_frame, text="Inspect Retrieval", command=self.inspect_retrieval).grid(row=1, column=1, sticky="ew", padx=3, pady=3)
        ttk.Button(action_frame, text="Clear Output", command=self.clear_output).grid(row=1, column=2, sticky="ew", padx=3, pady=3)
        ttk.Button(action_frame, text="Search 5 Scholarly Articles", command=self.manual_scholarly_search).grid(row=2, column=0, columnspan=3, sticky="ew", padx=3, pady=3)

        export_frame = ttk.Frame(center_frame)
        export_frame.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        for i in range(2):
            export_frame.columnconfigure(i, weight=1)

        ttk.Button(export_frame, text="Export Latest Response", command=self.export_latest_response_ui).grid(row=0, column=0, sticky="ew", padx=3, pady=3)
        ttk.Button(export_frame, text="Export Research Plan", command=self.export_research_plan_ui).grid(row=0, column=1, sticky="ew", padx=3, pady=3)
        ttk.Button(export_frame, text="Export Literature Map", command=self.export_literature_map_ui).grid(row=1, column=0, sticky="ew", padx=3, pady=3)
        ttk.Button(export_frame, text="Build Research Pack", command=self.build_research_pack_ui).grid(row=1, column=1, sticky="ew", padx=3, pady=3)

        # RIGHT PANEL
        right_frame = ttk.Frame(self, padding=16, style="Panel.TFrame")
        right_frame.grid(row=0, column=2, sticky="nsew")
        right_frame.columnconfigure(0, weight=1)
        right_frame.rowconfigure(0, weight=1)
        right_frame.grid_propagate(True)

        self.right_notebook = ttk.Notebook(right_frame)
        self.right_notebook.grid(row=0, column=0, sticky="nsew")

        # Scholarly tab
        scholarly_frame = ttk.Frame(self.right_notebook)
        scholarly_frame.rowconfigure(2, weight=1)
        scholarly_frame.rowconfigure(4, weight=1)
        scholarly_frame.columnconfigure(0, weight=1)
        self.right_notebook.add(scholarly_frame, text="Scholarly")

        self.scholarly_query_label = ttk.Label(scholarly_frame, text="Scholarly Query: --", font=("Helvetica", 10, "bold"))
        self.scholarly_query_label.grid(row=0, column=0, sticky="w", pady=(0, 6))

        self.scholarly_listbox = tk.Listbox(scholarly_frame, selectmode=tk.EXTENDED)
        self.scholarly_listbox.grid(row=1, column=0, sticky="nsew")
        self.scholarly_listbox.bind("<<ListboxSelect>>", self.on_scholarly_select)

        scholarly_scroll = ttk.Scrollbar(scholarly_frame, orient="vertical", command=self.scholarly_listbox.yview)
        scholarly_scroll.grid(row=1, column=1, sticky="ns")
        self.scholarly_listbox.configure(yscrollcommand=scholarly_scroll.set)

        scholarly_button_frame = ttk.Frame(scholarly_frame)
        scholarly_button_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(6, 6))
        for i in range(2):
            scholarly_button_frame.columnconfigure(i, weight=1)

        ttk.Button(scholarly_button_frame, text="Import Selected", command=self.import_selected_scholarly_results).grid(row=0, column=0, sticky="ew", padx=(0, 4))
        ttk.Button(scholarly_button_frame, text="Open Article Link", command=self.open_selected_scholarly_link).grid(row=0, column=1, sticky="ew", padx=(4, 0))

        self.details_text = tk.Text(scholarly_frame, wrap="word", height=18)
        self.details_text.grid(row=4, column=0, sticky="nsew")
        details_scroll = ttk.Scrollbar(scholarly_frame, orient="vertical", command=self.details_text.yview)
        details_scroll.grid(row=4, column=1, sticky="ns")
        self.details_text.configure(yscrollcommand=details_scroll.set)

        # Visuals tab
        visuals_frame = ttk.Frame(self.right_notebook)
        visuals_frame.columnconfigure(0, weight=1)
        visuals_frame.rowconfigure(2, weight=1)
        visuals_frame.rowconfigure(3, weight=0)
        self.right_notebook.add(visuals_frame, text="Visuals")

        visuals_button_frame = ttk.Frame(visuals_frame)
        visuals_button_frame.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        visuals_button_frame.columnconfigure(0, weight=2)
        visuals_button_frame.columnconfigure(1, weight=2)
        visuals_button_frame.columnconfigure(2, weight=1)

        ttk.Button(
            visuals_button_frame,
            text="Generate Charts",
            command=self.generate_visual_charts_ui,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 3))

        ttk.Button(
            visuals_button_frame,
            text="Search Images",
            command=self.search_topic_images_ui,
        ).grid(row=0, column=1, sticky="ew", padx=3)

        ttk.Button(
            visuals_button_frame,
            text="Open Image",
            command=self.open_selected_image_link,
        ).grid(row=0, column=2, sticky="ew", padx=(3, 0))

        ttk.Button(
            visuals_button_frame,
            text="Generate Diagram",
            command=self.generate_diagram_ui,
        ).grid(row=1, column=0, columnspan=3, sticky="ew", pady=(4, 0))

        self.visual_listbox = tk.Listbox(visuals_frame, selectmode=tk.SINGLE, height=10)
        self.visual_listbox.grid(row=1, column=0, sticky="nsew")
        self.visual_listbox.bind("<<ListboxSelect>>", self.on_visual_select)

        visual_scroll = ttk.Scrollbar(visuals_frame, orient="vertical", command=self.visual_listbox.yview)
        visual_scroll.grid(row=1, column=1, sticky="ns")
        self.visual_listbox.configure(yscrollcommand=visual_scroll.set)

        self.visual_image_label = ttk.Label(visuals_frame, anchor="center")
        self.visual_image_label.bind("<Button-1>", self.open_visual_zoom_window)
        self.visual_image_label.grid(row=2, column=0, sticky="nsew", pady=(8, 6))

        self.visual_caption_text = tk.Text(visuals_frame, wrap="word", height=8)
        self.visual_caption_text.grid(row=3, column=0, sticky="ew")

        def is_direct_image_url(self, url: str) -> bool:
            return str(url).lower().split("?")[0].endswith(
                (".png", ".jpg", ".jpeg", ".webp", ".gif")
            )



        # Trace tab
        trace_frame = ttk.Frame(self.right_notebook)
        trace_frame.rowconfigure(0, weight=1)
        trace_frame.columnconfigure(0, weight=1)
        self.right_notebook.add(trace_frame, text="Trace")

        self.trace_text = tk.Text(trace_frame, wrap="word")
        self.trace_text.grid(row=0, column=0, sticky="nsew")
        trace_scroll = ttk.Scrollbar(trace_frame, orient="vertical", command=self.trace_text.yview)
        trace_scroll.grid(row=0, column=1, sticky="ns")
        self.trace_text.configure(yscrollcommand=trace_scroll.set)

        ttk.Button(trace_frame, text="Refresh Trace", command=self.refresh_trace).grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        ttk.Button(
            visuals_button_frame,
            text="Explain Visual",
            command=self.explain_selected_visual_ui,
        ).grid(row=2, column=0, columnspan=3, sticky="ew", pady=(4, 0))

        ttk.Button(
            left_frame,
            text="Toggle Appearance",
            command=self.toggle_appearance,
            style="App.TButton",
        ).grid(row=13, column=0, sticky="ew", pady=(2, 8))

        ttk.Button(
            export_frame,
            text="Export PDF",
            command=self.export_output_pdf_ui,
            style="Primary.TButton",
        ).grid(row=2, column=0, columnspan=2, sticky="ew", padx=3, pady=3)

        ttk.Button(
            export_frame,
            text="Export PDF",
            command=self.export_output_pdf_ui,
            style="Primary.TButton",
        ).grid(row=2, column=0, columnspan=2, sticky="ew", padx=3, pady=3)

    def toggle_appearance(self) -> None:
        """
        Toggle between light and dark mode.
        """

        # flip mode
        self.use_dark_mode = not getattr(self, "use_dark_mode", False)

        # reapply theme
        from app.ui_theme import apply_ttk_theme, style_text_widget, style_listbox

        self.colors = apply_ttk_theme(self, use_dark=self.use_dark_mode)

        # re-style text widgets
        for widget in [
            getattr(self, "output_text", None),
            getattr(self, "input_entry", None),
            getattr(self, "details_text", None),
            getattr(self, "visual_caption_text", None),
            getattr(self, "trace_text", None),
            ]:
            if widget:
                style_text_widget(widget, self.colors)

        # re-style listboxes
        for widget in [
            getattr(self, "source_listbox", None),
            getattr(self, "workspace_listbox", None),
            getattr(self, "scholarly_listbox", None),
            getattr(self, "visual_listbox", None),
            ]:
            if widget:
                style_listbox(widget, self.colors)

        # update image panel background if exists
        if hasattr(self, "visual_image_label"):
            self.visual_image_label.configure(bg=self.colors.get("panel", "#FFFFFF"))

        self.write_output("Appearance toggled.\n")

    # ------------------------------------------------------------------
    # ASSISTANT LIFECYCLE
    # ------------------------------------------------------------------
    def _load_assistant(self) -> None:
        def task():
            try:
                self.write_output("Loading assistant...\n")
                assistant = ScientificResearchAssistant()

                def finish():
                    self.assistant = assistant
                    self.write_output("Assistant ready.\n")
                    self.refresh_trace()

                    if getattr(self.assistant, "pending_rebuild", False):
                        self.write_output(
                            "Source changes detected. Click 'Build / Rebuild Index' to update the index.\n")

                self.after(0, finish)

            except Exception as exc:
                def fail():
                    self.write_output(f"Failed to load assistant: {exc}\n")
                    messagebox.showerror("Assistant Load Error", str(exc))

                self.after(0, fail)

        threading.Thread(target=task, daemon=True).start()

    def refresh_assistant(self) -> None:
        try:
            self.write_output("\nReloading assistant...\n")
            self.assistant = ScientificResearchAssistant()
            self.write_output("Assistant reloaded successfully.\n")
            self.refresh_source_list()
            self.refresh_trace()
        except Exception as exc:
            self.write_output(f"Error reloading assistant: {exc}\n")
            messagebox.showerror("Reload Error", str(exc))

    def generate_visual_charts_ui(self) -> None:
        if not self.latest_scholarly_results:
            messagebox.showinfo("No Scholarly Results", "Run a scholarly search first.")
            return

        try:
            bar_path = save_scholarly_source_bar_chart(self.latest_scholarly_results)
            pie_path = save_scholarly_year_pie_chart(self.latest_scholarly_results)

            self.visual_listbox.delete(0, tk.END)
            self.latest_image_results = [
                {
                    "title": "Scholarly Results by Source (Bar Chart)",
                    "url": str(bar_path),
                    "description_url": str(bar_path),
                    "local_path": str(bar_path),
                    "source": "Local chart",
                    "image_policy": "generated from current scholarly results",
                },
                {
                    "title": "Scholarly Results by Year (Pie Chart)",
                    "url": str(pie_path),
                    "description_url": str(pie_path),
                    "local_path": str(pie_path),
                    "source": "Local chart",
                    "image_policy": "generated from current scholarly results",
                },
            ]

            for idx, item in enumerate(self.latest_image_results, start=1):
                self.visual_listbox.insert(tk.END, f"{idx}. {item['title']}")

            self.show_visual_image(bar_path)
            self.visual_caption_text.delete("1.0", tk.END)
            self.visual_caption_text.insert(
                tk.END,
                f"Generated charts from current scholarly results.\n\n"
                f"Bar chart:\n{bar_path}\n\n"
                f"Pie chart:\n{pie_path}"
            )

            self.write_output(SESSION_SEPARATOR)
            self.write_output(
                f"VISUAL CHARTS\n"
                f"Generated:\n- {bar_path}\n- {pie_path}\n"
            )

        except Exception as exc:
            messagebox.showerror("Visual Chart Error", str(exc))

    def export_output_pdf_ui(self) -> None:
        body = self.output_text.get("1.0", tk.END).strip()

        if not body:
            messagebox.showinfo("No Output", "There is no output to export.")
            return

        file_path = filedialog.asksaveasfilename(
            title="Save PDF Report",
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
        )

        if not file_path:
            return

        try:
            export_text_to_pdf(
                output_path=Path(file_path),
                title="Scientific Research Assistant Report",
                body=body,
            )
            messagebox.showinfo("Export Complete", f"PDF saved to:\n{file_path}")
        except Exception as exc:
            messagebox.showerror("PDF Export Error", str(exc))
    def ensure_assistant_loaded(self) -> bool:
        if self.assistant is not None:
            return True

        self.write_output("Loading assistant now...\n")

        try:
            self.assistant = ScientificResearchAssistant()
            self.write_output("Assistant ready.\n")
            self.refresh_trace()
            return True
        except Exception as exc:
            self.write_output(f"Failed to load assistant: {exc}\n")
            messagebox.showerror("Assistant Load Error", str(exc))
            return False

    def set_busy_state(self, is_busy: bool, message: str = "") -> None:
        state = "disabled" if is_busy else "normal"

        for widget in self.winfo_children():
            self._set_widget_state_recursive(widget, state)

        if message:
            self.write_output(message + "\n")

    def _set_widget_state_recursive(self, widget, state: str) -> None:
        try:
            if isinstance(widget, ttk.Button):
                widget.configure(state=state)
        except Exception:
            pass

        for child in widget.winfo_children():
            self._set_widget_state_recursive(child, state)
    # ------------------------------------------------------------------
    # HELPERS
    # ------------------------------------------------------------------
    def count_current_sources(self) -> int:
        count = 0
        if not DATA_DIR.exists():
            return 0

        for path in DATA_DIR.rglob("*"):
            if path.is_file() and path.suffix.lower() in SUPPORTED_FILE_TYPES:
                count += 1
        return count

    def can_add_more_sources(self, requested_count: int = 1) -> bool:
        current_count = self.count_current_sources()
        if current_count + requested_count > MAX_SOURCE_DOCUMENTS:
            messagebox.showwarning(
                "Document Limit Reached",
                f"You already have {current_count} documents loaded.\n"
                f"Requested additional: {requested_count}\n"
                f"Current limit: {MAX_SOURCE_DOCUMENTS}."
            )
            return False
        return True

    def update_progress_ui(self, status: str, current: int, total: int, eta_text: str) -> None:
        def _update():
            self.status_label.config(text=f"Status: {status}")
            self.eta_label.config(text=f"ETA: {eta_text or '--'}")
            percent = int((current / total) * 100) if total > 0 else 0
            self.progress_bar["value"] = percent

        self.after(0, _update)

    def open_path(self, path: Path) -> None:
        try:
            webbrowser.open(path.resolve().as_uri())
        except Exception as exc:
            messagebox.showerror("Open Path Error", str(exc))

    def open_exports_folder(self) -> None:
        export_dir = ensure_export_dir()
        self.open_path(export_dir)

    def open_latest_pack(self) -> None:
        if not self.latest_pack_dir:
            messagebox.showinfo("No Pack", "No research pack has been built yet.")
            return

        index_path = Path(self.latest_pack_dir) / "index.html"
        if index_path.exists():
            self.open_path(index_path)
        else:
            self.open_path(Path(self.latest_pack_dir))

    # ------------------------------------------------------------------
    # WORKSPACES
    # ------------------------------------------------------------------
    def refresh_workspace_list(self) -> None:
        self.workspace_listbox.delete(0, tk.END)
        ensure_workspace_dir()
        for path in list_workspaces():
            self.workspace_listbox.insert(tk.END, path.stem)

    def save_workspace_ui(self) -> None:
        name = simpledialog.askstring("Save Workspace", "Enter workspace name:")
        if not name:
            return

        payload = {
            "latest_query": self.latest_query,
            "latest_route": self.latest_route,
            "latest_result": result_to_dict(self.latest_route, self.latest_result),
            "latest_scholarly_results": self.latest_scholarly_results,
            "latest_scholarly_query": self.latest_scholarly_query,
            "latest_literature_map": self._literature_map_to_dict(),
            "latest_research_plan": self._research_plan_to_dict(),
        }

        path = save_workspace(name, payload)
        self.refresh_workspace_list()
        self.write_output(SESSION_SEPARATOR)
        self.write_output(f"WORKSPACE SAVE\nSaved workspace: {path}\n")

    def load_selected_workspace_ui(self) -> None:
        selection = self.workspace_listbox.curselection()
        if not selection:
            messagebox.showinfo("No Selection", "Select a workspace first.")
            return

        name = self.workspace_listbox.get(selection[0])
        path = ensure_workspace_dir() / f"{name}.json"
        if not path.exists():
            messagebox.showerror("Missing Workspace", f"Workspace not found: {path}")
            return

        payload = load_workspace(path)
        data = payload.get("data", {})

        self.latest_query = data.get("latest_query", "")
        self.latest_route = data.get("latest_route", "")
        self.latest_scholarly_results = data.get("latest_scholarly_results", [])
        self.latest_scholarly_query = data.get("latest_scholarly_query", "")
        self.latest_literature_map = data.get("latest_literature_map")
        self.latest_research_plan = data.get("latest_research_plan")

        self.refresh_scholarly_results_list()
        self.details_text.delete("1.0", tk.END)
        self.visual_listbox.delete(0, tk.END)
        self.visual_caption_text.delete("1.0", tk.END)
        self.visual_image_label.configure(image="")

        self.write_output(SESSION_SEPARATOR)
        self.write_output(f"WORKSPACE LOAD\nLoaded workspace: {payload.get('name', name)}\nSaved at: {payload.get('saved_at', 'Unknown')}\n")
        self.write_output(f"Restored latest query: {self.latest_query or '--'}\n")

    def delete_selected_workspace_ui(self) -> None:
        selection = self.workspace_listbox.curselection()
        if not selection:
            messagebox.showinfo("No Selection", "Select a workspace first.")
            return

        name = self.workspace_listbox.get(selection[0])
        path = ensure_workspace_dir() / f"{name}.json"
        if path.exists():
            delete_workspace(path)
        self.refresh_workspace_list()
        self.write_output(SESSION_SEPARATOR)
        self.write_output(f"WORKSPACE DELETE\nDeleted workspace: {name}\n")

    def _literature_map_to_dict(self):
        lm = self.latest_literature_map
        if not lm:
            return None

        return {
            "active_query": getattr(lm, "active_query", ""),
            "top_sources": [
                {
                    "source_file": getattr(x, "source_file", ""),
                    "title": getattr(x, "title", None),
                    "score": getattr(x, "score", 0.0),
                    "reason": getattr(x, "reason", ""),
                    "dominant_topics": getattr(x, "dominant_topics", []),
                }
                for x in getattr(lm, "top_sources", [])
            ],
            "clusters": [
                {
                    "cluster_name": getattr(x, "cluster_name", ""),
                    "source_files": getattr(x, "source_files", []),
                    "top_terms": getattr(x, "top_terms", []),
                    "summary": getattr(x, "summary", ""),
                }
                for x in getattr(lm, "clusters", [])
            ],
            "major_themes": getattr(lm, "major_themes", []),
            "possible_conflicts_or_gaps": getattr(lm, "possible_conflicts_or_gaps", []),
        }

    def _research_plan_to_dict(self):
        rp = self.latest_research_plan
        if not rp:
            return None

        return {
            "topic_summary": getattr(rp, "topic_summary", ""),
            "current_understanding": getattr(rp, "current_understanding", []),
            "key_uncertainties": getattr(rp, "key_uncertainties", []),
            "recommended_next_questions": getattr(rp, "recommended_next_questions", []),
            "recommended_sources_to_add": getattr(rp, "recommended_sources_to_add", []),
            "practical_next_steps": getattr(rp, "practical_next_steps", []),
        }

    # ------------------------------------------------------------------
    # SOURCE PANELS
    # ------------------------------------------------------------------
    def refresh_source_list(self) -> None:
        self.source_listbox.delete(0, tk.END)
        if not DATA_DIR.exists():
            return

        files = []
        for path in DATA_DIR.rglob("*"):
            if path.is_file() and path.suffix.lower() in SUPPORTED_FILE_TYPES:
                try:
                    files.append(path.relative_to(DATA_DIR))
                except Exception:
                    files.append(path)

        for idx, file_path in enumerate(sorted(files, key=lambda p: str(p).lower()), start=1):
            label = f"{idx}. {file_path}"

            meta_path = DATA_DIR / file_path
            meta_path = meta_path.with_name(meta_path.name + ".meta.json")

            if meta_path.exists():
                try:
                    import json
                    meta = json.loads(meta_path.read_text(encoding="utf-8"))

                    if meta.get("excluded"):
                        label += "  [Excluded]"
                    elif meta.get("user_trusted"):
                        label += "  [Trusted]"
                    else:
                        label += "  [Local]"
                except Exception:
                    label += "  [Local]"
            else:
                label += "  [Local]"

            self.source_listbox.insert(tk.END, label)

    def clear_scholarly_results(self) -> None:
        self.latest_scholarly_results = []
        self.scholarly_listbox.delete(0, tk.END)
        self.details_text.delete("1.0", tk.END)
        self.scholarly_query_label.config(text="Scholarly Query: --")

    def refresh_scholarly_results_list(self) -> None:
        self.scholarly_listbox.delete(0, tk.END)
        self.scholarly_query_label.config(text=f"Scholarly Query: {self.latest_scholarly_query or '--'}")

        for idx, item in enumerate(self.latest_scholarly_results, start=1):
            title = item.get("title") or "Untitled article"
            year = item.get("year") or "----"
            source = item.get("source") or "Unknown"
            score = item.get("relevance_score", 0.0)
            self.scholarly_listbox.insert(
                tk.END,
                f"{idx}. [{source} | {year} | score={score}] {title}"
            )

    def on_scholarly_select(self, _event=None) -> None:
        selections = self.scholarly_listbox.curselection()
        if not selections:
            return

        index = selections[0]
        if index >= len(self.latest_scholarly_results):
            return

        self.render_scholarly_details(self.latest_scholarly_results[index])

    def render_scholarly_details(self, item: dict) -> None:
        self.details_text.delete("1.0", tk.END)

        title = item.get("title") or "Untitled article"
        authors = ", ".join(item.get("authors", [])) if item.get("authors") else "Unknown authors"
        year = item.get("year") or "----"
        source = item.get("source") or "Unknown"
        journal = item.get("journal") or "Unknown journal"
        doi = item.get("doi") or "N/A"
        pmid = item.get("pmid") or "N/A"
        url = item.get("url") or "N/A"
        score = item.get("relevance_score", 0.0)
        abstract = item.get("abstract") or "No abstract available."

        text = (
            f"Title:\n{title}\n\n"
            f"Authors:\n{authors}\n\n"
            f"Year: {year}\n"
            f"Source: {source}\n"
            f"Journal: {journal}\n"
            f"Relevance Score: {score}\n"
            f"DOI: {doi}\n"
            f"PMID: {pmid}\n"
            f"URL:\n{url}\n\n"
            f"Abstract / Summary:\n{abstract}\n"
        )
        self.details_text.insert(tk.END, text)

    # ------------------------------------------------------------------
    # VISUALS
    # ------------------------------------------------------------------
    def show_visual_image(self, path: Path) -> None:
        try:
            image = Image.open(path)
            image.thumbnail((430, 340))
            photo = ImageTk.PhotoImage(image)

            self.current_visual_photo = photo
            self.current_visual_path = path
            self.visual_image_label.configure(image=photo)
        except Exception as exc:
            self.visual_caption_text.delete("1.0", tk.END)
            self.visual_caption_text.insert(tk.END, f"Could not display image:\n{exc}")

    def generate_diagram_ui(self) -> None:
        query = self.latest_query.strip() if self.latest_query else ""

        if not query:
            query = simpledialog.askstring("Diagram", "Enter topic:")
            if not query:
                return

        def task():
            try:
                self.write_output("\nSearching article-linked scientific figures first...\n")

                article_figures = []
                try:
                    article_figures = search_scientific_article_figures(query, article_limit=4, figure_limit=6)

                    article_figures = [
                        item for item in article_figures
                        if self.is_direct_image_url(item.get("url", ""))
                           or self.is_direct_image_url(item.get("thumb_url", ""))
                    ]
                    self.write_output(f"Scientific article figure candidates found: {len(article_figures)}\n")
                except Exception as fig_exc:
                    self.write_output(f"Scientific article figure search error: {fig_exc}\n")

                if article_figures:
                    best = article_figures[0]
                    self.latest_image_results = article_figures

                    def update_ui_with_article_result():
                        self.visual_listbox.delete(0, tk.END)

                        for idx, item in enumerate(article_figures, start=1):
                            score = item.get("visual_relevance_score", 0.0)
                            self.visual_listbox.insert(
                                tk.END,
                                f"{idx}. [{score}] {item.get('title', 'Untitled figure')}"
                            )

                        self.visual_image_label.configure(image="")
                        self.visual_caption_text.delete("1.0", tk.END)
                        self.visual_caption_text.insert(
                            tk.END,
                            f"Best reputable scientific figure candidate selected.\n\n"
                            f"Article:\n{best.get('article_title', 'Unknown article')}\n\n"
                            f"Journal:\n{best.get('journal', 'Unknown journal')}\n\n"
                            f"Year:\n{best.get('year', 'Unknown')}\n\n"
                            f"Source:\n{best.get('source', 'Europe PMC / PMC')}\n\n"
                            f"Open the link to view the article figure/page."
                        )

                    self.after(0, update_ui_with_article_result)
                    self.write_output("Scientific article figure candidate found. AI fallback not used.\n")
                    return

                self.write_output("No suitable article figure found. Searching subject/process visuals...\n")

                free_results = []
                try:
                    free_results = search_wikimedia_images(query, limit=6)
                    self.write_output(f"Free scientific visual results found: {len(free_results)}\n")
                except Exception as search_exc:
                    self.write_output(f"Free visual search error: {search_exc}\n")

                if free_results:
                    best = free_results[0]
                    self.latest_image_results = free_results

                    def update_ui_with_free_result():
                        self.visual_listbox.delete(0, tk.END)

                        for idx, item in enumerate(free_results, start=1):
                            score = item.get("visual_relevance_score", 0.0)
                            self.visual_listbox.insert(
                                tk.END,
                                f"{idx}. [{score}] {item.get('title', 'Untitled image')}"
                            )

                        image_url = best.get("thumb_url") or best.get("url")
                        local_path = download_image_for_ui(
                            image_url,
                            filename_hint="best_scientific_visual"
                        )
                        best["local_path"] = str(local_path)

                        self.show_visual_image(local_path)

                        self.visual_caption_text.delete("1.0", tk.END)
                        self.visual_caption_text.insert(
                            tk.END,
                            f"Best free scientific visual selected automatically.\n\n"
                            f"Title:\n{best.get('title', 'Untitled image')}\n\n"
                            f"Source:\n{best.get('source', 'Unknown')}\n\n"
                            f"Policy:\n{best.get('image_policy', 'free scientific source')}\n\n"
                            f"Relevance Score:\n{best.get('visual_relevance_score', 'N/A')}\n\n"
                            f"URL:\n{best.get('description_url') or best.get('url') or 'N/A'}"
                        )

                    self.after(0, update_ui_with_free_result)
                    self.write_output("Free scientific visual found and displayed. AI fallback not used.\n")
                    return

                self.write_output("No suitable scientific figure or visual found. Generating AI fallback diagram...\n")

                path = generate_scientific_diagram(query)

                result = {
                    "title": f"AI Diagram: {query}",
                    "url": str(path),
                    "description_url": str(path),
                    "local_path": str(path),
                    "source": "AI-generated fallback",
                    "image_policy": "fallback only",
                }

                self.latest_image_results = [result]

                def update_ui_with_ai_result():
                    self.visual_listbox.delete(0, tk.END)
                    self.visual_listbox.insert(tk.END, f"1. AI Diagram: {query}")
                    self.show_visual_image(path)
                    self.visual_caption_text.delete("1.0", tk.END)
                    self.visual_caption_text.insert(
                        tk.END,
                        f"AI-generated fallback diagram for:\n{query}\n\n"
                        f"This was used only because no suitable scientific source visual was found.\n\n"
                        f"Saved at:\n{path}"
                    )

                self.after(0, update_ui_with_ai_result)
                self.write_output(f"Diagram generated: {path}\n")

            except Exception as e:
                self.write_output(f"Diagram error: {e}\n")

        threading.Thread(target=task, daemon=True).start()

    def explain_selected_visual_ui(self) -> None:
        selection = self.visual_listbox.curselection()
        if not selection:
            messagebox.showinfo("No Selection", "Select a visual first.")
            return

        index = selection[0]
        if index >= len(self.latest_image_results):
            return

        item = self.latest_image_results[index]
        title = item.get("title", "Untitled visual")
        source = item.get("source", "Unknown")
        context_query = self.latest_query or "the current scientific topic"
        caption = item.get("caption", "")

        self.write_output(SESSION_SEPARATOR)
        self.write_output(
            f"VISUAL EXPLANATION\n"
            f"Selected Visual: {title}\n"
            f"Source: {source}\n\n"
            f"Topic Context:\n{context_query}\n\n"
            f"What to look for:\n"
            f"1. Identify the main structures or entities shown\n"
            f"2. Follow the order of the process from start to finish\n"
            f"3. Connect the figure back to the question asked\n\n"
            f"Figure/Caption Context:\n{caption[:1200] if caption else 'No caption text available.'}\n"
        )
    def search_topic_images_ui(self) -> None:
        query = self.latest_query.strip() if self.latest_query else ""
        if not query:
            query = simpledialog.askstring("Topic Image Search", "Enter topic for image search:")

        if not query:
            return

        def task() -> None:
            try:
                results = search_wikimedia_images(query, limit=6)
                self.latest_image_results = results

                def update_ui():
                    self.visual_listbox.delete(0, tk.END)

                    for idx, item in enumerate(results, start=1):
                        score = item.get("visual_relevance_score", 0.0)
                        self.visual_listbox.insert(
                            tk.END,
                            f"{idx}. [{score}] {item.get('title', 'Untitled image')}"
                        )

                    self.visual_caption_text.delete("1.0", tk.END)

                    if results:
                        best = results[0]
                        try:
                            image_url = best.get("thumb_url") or best.get("url")
                            local_path = download_image_for_ui(image_url, filename_hint="best_topic_visual")
                            best["local_path"] = str(local_path)
                            self.show_visual_image(local_path)
                        except Exception as img_exc:
                            self.visual_caption_text.insert(
                                tk.END,
                                f"Best result found, but inline display failed:\n{img_exc}\n\n"
                            )

                        self.visual_caption_text.insert(
                            tk.END,
                            f"Best free scientific visual selected automatically.\n\n"
                            f"Query:\n{query}\n\n"
                            f"Source:\n{best.get('source', 'Unknown')}\n\n"
                            f"Policy:\n{best.get('image_policy', 'free scientific source')}\n\n"
                            f"Relevance Score:\n{best.get('visual_relevance_score', 'N/A')}\n\n"
                            f"Use Generate Diagram only if these free-source visuals are not sufficient."
                        )
                    else:
                        self.visual_caption_text.insert(
                            tk.END,
                            f"No strong free scientific visuals were found for:\n{query}\n\n"
                            f"AI fallback may be used as a last resort."
                        )

                self.after(0, update_ui)

                self.write_output(SESSION_SEPARATOR)
                self.write_output(
                    f"TOPIC IMAGE SEARCH\n"
                    f"Query: {query}\n"
                    f"Found {len(results)} ranked free scientific visual result(s).\n"
                )

            except Exception as exc:
                self.write_output(f"Topic image search error: {exc}\n")
                messagebox.showerror("Topic Image Search Error", str(exc))

        threading.Thread(target=task, daemon=True).start()

    def generate_diagram_ui(self) -> None:
        query = self.latest_query.strip() if self.latest_query else ""

        if not query:
            query = simpledialog.askstring("Diagram", "Enter topic:")
            if not query:
                return

        def task():
            try:
                self.write_output("\nSearching free scientific visuals first...\n")
                self.write_output(f"Visual search query: {query}\n")

                free_results = []
                try:
                    free_results = search_wikimedia_images(query, limit=6)
                    article_figures = [
                        item for item in article_figures
                        if self.is_direct_image_url(item.get("url", ""))
                           or self.is_direct_image_url(item.get("thumb_url", ""))
                    ]
                    self.write_output(f"Visual search completed. Results found: {len(free_results)}\n")

                    if free_results:
                        self.write_output("Top visual candidates:\n")
                        for idx, item in enumerate(free_results[:3], start=1):
                            self.write_output(
                                f"{idx}. {item.get('title', 'Untitled image')} | "
                                f"score={item.get('visual_relevance_score', 'N/A')} | "
                                f"url={item.get('url', 'N/A')}\n"
                            )
                except Exception as search_exc:
                    self.write_output(f"Free visual search error: {search_exc}\n")

                if free_results:
                    best = free_results[0]
                    self.latest_image_results = free_results

                    def update_ui_with_free_result():
                        self.visual_listbox.delete(0, tk.END)

                        for idx, item in enumerate(free_results, start=1):
                            score = item.get("visual_relevance_score", 0.0)
                            self.visual_listbox.insert(
                                tk.END,
                                f"{idx}. [{score}] {item.get('title', 'Untitled image')}"
                            )

                        image_url = best.get("thumb_url") or best.get("url")
                        local_path = download_image_for_ui(
                            image_url,
                            filename_hint="best_scientific_visual"
                        )
                        best["local_path"] = str(local_path)

                        self.show_visual_image(local_path)

                        self.visual_caption_text.delete("1.0", tk.END)
                        self.visual_caption_text.insert(
                            tk.END,
                            f"Best free scientific visual selected automatically.\n\n"
                            f"Title:\n{best.get('title', 'Untitled image')}\n\n"
                            f"Source:\n{best.get('source', 'Unknown')}\n\n"
                            f"Policy:\n{best.get('image_policy', 'free scientific source')}\n\n"
                            f"Relevance Score:\n{best.get('visual_relevance_score', 'N/A')}\n\n"
                            f"URL:\n{best.get('description_url') or best.get('url') or 'N/A'}"
                        )

                    self.after(0, update_ui_with_free_result)

                    self.write_output("Free scientific visual found and displayed. AI fallback not used.\n")
                    return

                self.write_output("No suitable free scientific visual found. Generating AI fallback diagram...\n")

                path = generate_scientific_diagram(query)

                result = {
                    "title": f"AI Diagram: {query}",
                    "url": str(path),
                    "description_url": str(path),
                    "local_path": str(path),
                    "source": "AI-generated fallback",
                    "image_policy": "fallback only",
                }

                self.latest_image_results = [result]

                def update_ui_with_ai_result():
                    self.visual_listbox.delete(0, tk.END)
                    self.visual_listbox.insert(tk.END, f"1. AI Diagram: {query}")
                    self.show_visual_image(path)
                    self.visual_caption_text.delete("1.0", tk.END)
                    self.visual_caption_text.insert(
                        tk.END,
                        f"AI-generated fallback diagram for:\n{query}\n\n"
                        f"This was used only because no suitable free scientific visual was found.\n\n"
                        f"Saved at:\n{path}"
                    )

                self.after(0, update_ui_with_ai_result)

                self.write_output(f"Diagram generated: {path}\n")

            except Exception as e:
                self.write_output(f"Diagram error: {e}\n")

        threading.Thread(target=task, daemon=True).start()

    def on_visual_select(self, _event=None) -> None:
        selection = self.visual_listbox.curselection()
        if not selection:
            return

        index = selection[0]
        if index >= len(self.latest_image_results):
            return

        item = self.latest_image_results[index]

        try:
            local_path = item.get("local_path")

            if local_path:
                path = Path(local_path)
            else:
                image_url = item.get("thumb_url") or item.get("url")
                filename_hint = f"visual_{index+1}"
                path = download_image_for_ui(image_url, filename_hint=filename_hint)
                item["local_path"] = str(path)

            self.show_visual_image(path)

            self.visual_caption_text.delete("1.0", tk.END)
            self.visual_caption_text.insert(
                tk.END,
                f"Title:\n{item.get('title', 'Untitled image')}\n\n"
                f"Source:\n{item.get('source', 'Unknown')}\n\n"
                f"Policy:\n{item.get('image_policy', 'not specified')}\n\n"
                f"Relevance Score:\n{item.get('visual_relevance_score', 'N/A')}\n\n"
                f"Image URL:\n{item.get('url', 'N/A')}\n\n"
                f"Description URL:\n{item.get('description_url', 'N/A')}\n"
            )

        except Exception as exc:
            self.visual_caption_text.delete("1.0", tk.END)
            self.visual_caption_text.insert(tk.END, f"Could not load selected image:\n{exc}")

    def open_selected_image_link(self) -> None:
        selection = self.visual_listbox.curselection()
        if not selection:
            messagebox.showinfo("No Selection", "Select a chart or image first.")
            return

        index = selection[0]
        if index >= len(self.latest_image_results):
            return

        item = self.latest_image_results[index]
        url = item.get("description_url") or item.get("url") or item.get("local_path")
        if not url:
            return

        try:
            if str(url).startswith("http"):
                webbrowser.open(url)
            else:
                self.open_path(Path(str(url)))
        except Exception as exc:
            messagebox.showerror("Open Image Error", str(exc))

    def open_visual_zoom_window(self, _event=None) -> None:
        if not self.current_visual_path:
            messagebox.showinfo("No Image", "Select or generate an image first.")
            return

        zoom_window = tk.Toplevel(self)
        zoom_window.title("Visual Preview")
        zoom_window.geometry("900x700")

        canvas = tk.Canvas(zoom_window, bg="black")
        canvas.pack(fill="both", expand=True)

        image = Image.open(self.current_visual_path)
        zoom_state = {"scale": 1.0, "photo": None}

        def render():
            scale = zoom_state["scale"]
            resized = image.copy()
            width = int(resized.width * scale)
            height = int(resized.height * scale)
            resized = resized.resize((width, height))

            photo = ImageTk.PhotoImage(resized)
            zoom_state["photo"] = photo

            canvas.delete("all")
            canvas.create_image(20, 20, anchor="nw", image=photo)
            canvas.configure(scrollregion=canvas.bbox("all"))

        def zoom_in(event=None):
            zoom_state["scale"] *= 1.2
            render()

        def zoom_out(event=None):
            zoom_state["scale"] /= 1.2
            render()

        zoom_window.bind("+", zoom_in)
        zoom_window.bind("-", zoom_out)
        zoom_window.bind("<MouseWheel>", lambda e: zoom_in() if e.delta > 0 else zoom_out())

        render()
    # ------------------------------------------------------------------
    # SOURCE MANAGEMENT
    # ------------------------------------------------------------------
    def add_local_files(self) -> None:
        file_paths = filedialog.askopenfilenames(
            title="Select source files",
            filetypes=[
                ("Supported files", "*.pdf *.epub *.txt *.md"),
                ("PDF files", "*.pdf"),
                ("EPUB files", "*.epub"),
                ("Text files", "*.txt *.md"),
                ("All files", "*.*"),
            ],
        )

        if not file_paths:
            return

        current_count = self.count_current_sources()
        remaining_slots = MAX_SOURCE_DOCUMENTS - current_count
        if remaining_slots <= 0:
            messagebox.showwarning(
                "Document Limit Reached",
                f"You already have {current_count} documents loaded.\nCurrent limit: {MAX_SOURCE_DOCUMENTS}."
            )
            return

        valid_files = [Path(file_path) for file_path in file_paths if Path(file_path).suffix.lower() in SUPPORTED_FILE_TYPES]
        if not valid_files:
            messagebox.showwarning("No Valid Files", "No supported files were selected.")
            return

        if len(valid_files) > remaining_slots:
            messagebox.showwarning(
                "Too Many Files",
                f"You selected {len(valid_files)} valid files, but only {remaining_slots} slot(s) remain.\n\nOnly the first {remaining_slots} file(s) will be added."
            )
            valid_files = valid_files[:remaining_slots]

        target_dir = DATA_DIR / "uploaded_ui_sources"
        target_dir.mkdir(parents=True, exist_ok=True)

        copied = 0
        for src in valid_files:
            shutil.copy2(src, target_dir / src.name)
            copied += 1

        self.write_output(SESSION_SEPARATOR)
        self.write_output(f"LOCAL FILE IMPORT\nAdded {copied} local source file(s). Current total: {self.count_current_sources()}\n")
        self.refresh_source_list()
        self.write_output("Index rebuild is pending. Click 'Build / Rebuild Index'.\n")

    def add_url_source(self) -> None:
        if not self.can_add_more_sources():
            return

        url = simpledialog.askstring("Add URL", "Enter source URL:")
        if not url:
            return

        def task() -> None:
            try:
                saved_path = add_source_from_url(url.strip())
                self.write_output(SESSION_SEPARATOR)
                self.write_output(f"URL IMPORT\nAdded URL source: {saved_path.name}\n")
                self.refresh_source_list()
                self.write_output("Index rebuild is pending. Click 'Build / Rebuild Index'.\n")
            except Exception as exc:
                self.write_output(f"Failed to add URL source: {exc}\n")
                messagebox.showerror("URL Error", str(exc))

        threading.Thread(target=task, daemon=True).start()

    def add_doi_source(self) -> None:
        if not self.can_add_more_sources():
            return

        doi = simpledialog.askstring("Add DOI", "Enter DOI:")
        if not doi:
            return

        def task() -> None:
            try:
                saved_path = add_source_from_identifier(doi.strip())
                self.write_output(SESSION_SEPARATOR)
                self.write_output(f"DOI IMPORT\nAdded DOI source: {saved_path.name}\n")
                self.refresh_source_list()
                self.write_output("Index rebuild is pending. Click 'Build / Rebuild Index'.\n")
            except Exception as exc:
                self.write_output(f"Failed to add DOI source: {exc}\n")
                messagebox.showerror("DOI Error", str(exc))

        threading.Thread(target=task, daemon=True).start()

    def add_pmid_source(self) -> None:
        if not self.can_add_more_sources():
            return

        pmid = simpledialog.askstring("Add PMID", "Enter PMID:")
        if not pmid:
            return

        def task() -> None:
            try:
                saved_path = add_source_from_identifier(pmid.strip())
                self.write_output(SESSION_SEPARATOR)
                self.write_output(f"PMID IMPORT\nAdded PMID source: {saved_path.name}\n")
                self.refresh_source_list()
                self.write_output("Index rebuild is pending. Click 'Build / Rebuild Index'.\n")
            except Exception as exc:
                self.write_output(f"Failed to add PMID source: {exc}\n")
                messagebox.showerror("PMID Error", str(exc))

        threading.Thread(target=task, daemon=True).start()

    def import_selected_scholarly_results(self) -> None:
        selections = self.scholarly_listbox.curselection()
        if not selections:
            messagebox.showinfo("No Selection", "Select one or more scholarly results first.")
            return

        if not self.can_add_more_sources(requested_count=len(selections)):
            return

        imported_count = 0
        for index in selections:
            if index >= len(self.latest_scholarly_results):
                continue

            item = self.latest_scholarly_results[index]
            try:
                if item.get("pmid"):
                    add_source_from_identifier(str(item["pmid"]))
                elif item.get("doi"):
                    add_source_from_identifier(str(item["doi"]))
                elif item.get("url"):
                    add_source_from_url(str(item["url"]))
                else:
                    continue
                imported_count += 1
            except Exception as exc:
                self.write_output(f"Import scholarly result error: {exc}\n")

        self.write_output(SESSION_SEPARATOR)
        self.write_output(f"SCHOLARLY RESULT IMPORT\nImported {imported_count} scholarly result(s).\n")
        self.refresh_source_list()
        self.write_output("Index rebuild is pending. Click 'Build / Rebuild Index'.\n")

    def open_selected_scholarly_link(self) -> None:
        selections = self.scholarly_listbox.curselection()
        if not selections:
            messagebox.showinfo("No Selection", "Select a scholarly result first.")
            return

        index = selections[0]
        if index >= len(self.latest_scholarly_results):
            return

        url = self.latest_scholarly_results[index].get("url")
        if not url:
            messagebox.showwarning("No URL", "This result does not have a URL.")
            return

        try:
            webbrowser.open(url)
        except Exception as exc:
            messagebox.showerror("Open Link Error", str(exc))

    def remove_selected_local_sources(self) -> None:
        selections = list(self.source_listbox.curselection())
        if not selections:
            messagebox.showinfo("No Selection", "Select one or more local sources first.")
            return

        files = []
        for path in DATA_DIR.rglob("*"):
            if path.is_file() and path.suffix.lower() in SUPPORTED_FILE_TYPES:
                try:
                    files.append(path.relative_to(DATA_DIR))
                except Exception:
                    files.append(path)
        files = sorted(files, key=lambda p: str(p).lower())

        removed = 0
        for selection_index in reversed(selections):
            if selection_index >= len(files):
                continue

            rel_path = files[selection_index]
            full_path = DATA_DIR / rel_path

            try:
                if full_path.exists():
                    full_path.unlink()
                    removed += 1

                meta_path = full_path.with_name(full_path.name + ".meta.json")
                if meta_path.exists():
                    meta_path.unlink()

            except Exception as exc:
                self.write_output(f"Remove source error: {exc}\n")

        self.write_output(SESSION_SEPARATOR)
        self.write_output(f"LOCAL SOURCE REMOVAL\nRemoved {removed} local source(s).\n")
        self.refresh_source_list()
        self.write_output("Index rebuild is pending. Click 'Build / Rebuild Index'.\n")

    def search_top_scholarly_articles(self, query: str) -> None:
        try:
            self.latest_scholarly_query = query
            self.clear_scholarly_results()

            self.write_output("\nSearching for 5 relevant scholarly articles...\n")
            results = search_scholarly_articles(query, limit=5)

            self.latest_scholarly_results = results
            self.latest_scholarly_query = query
            self.refresh_scholarly_results_list()

            if not results:
                self.write_output("No scholarly articles found.\n")
                return

            self.write_output("Top 5 scholarly articles found:\n")
            for idx, item in enumerate(results, start=1):
                title = item.get("title") or "Untitled article"
                authors = ", ".join(item.get("authors", [])[:3]) if item.get("authors") else "Unknown authors"
                year = item.get("year") or "----"
                source = item.get("source") or "Unknown"
                doi = item.get("doi") or "N/A"
                pmid = item.get("pmid") or "N/A"
                score = item.get("relevance_score", 0.0)
                url = item.get("url") or "N/A"

                self.write_output(
                    f"{idx}. {title}\n"
                    f"   Source: {source}\n"
                    f"   Authors: {authors}\n"
                    f"   Year: {year}\n"
                    f"   Relevance Score: {score}\n"
                    f"   DOI: {doi}\n"
                    f"   PMID: {pmid}\n"
                    f"   URL: {url}\n\n"
                )

            if self.latest_scholarly_results:
                self.render_scholarly_details(self.latest_scholarly_results[0])

        except Exception as exc:
            self.write_output(f"Scholarly search error: {exc}\n")
            messagebox.showerror("Scholarly Search Error", str(exc))

    def manual_scholarly_search(self) -> None:
        query = self.input_entry.get("1.0", tk.END).strip()
        if not query:
            query = simpledialog.askstring("Scholarly Search", "Enter search query:")
        if not query:
            return

        def task() -> None:
            self.write_output(SESSION_SEPARATOR)
            self.write_output(f"SCHOLARLY SEARCH QUERY\n{query}\n\n")
            self.search_top_scholarly_articles(query.strip())

        threading.Thread(target=task, daemon=True).start()

    # ------------------------------------------------------------------
    # INDEX BUILDING
    # ------------------------------------------------------------------
    def build_index_manually(self) -> None:

        if not self.ensure_assistant_loaded():
            return

        def task() -> None:
            try:
                self.update_progress_ui("Starting rebuild...", 0, 100, "")
                self.write_output(SESSION_SEPARATOR)
                self.write_output("INDEX BUILD\nBuilding / rebuilding index...\n")

                if self.assistant is not None:
                    self.assistant.vector_store = None

                self.assistant.rebuild_index(
                    progress_callback=self.update_progress_ui,
                    force_rebuild=True,
                )

                self.write_output("Index rebuild complete.\n")
                self.refresh_trace()

            except Exception as exc:
                self.write_output(f"Index build error: {exc}\n")
                messagebox.showerror("Index Build Error", str(exc))
                self.update_progress_ui("Build failed.", 0, 100, "")

        threading.Thread(target=task, daemon=True).start()

    # ------------------------------------------------------------------
    # EXPORTS
    # ------------------------------------------------------------------
    def export_latest_response_ui(self) -> None:
        if not self.latest_result or not self.latest_query or not self.latest_route:
            messagebox.showinfo("No Response", "Ask a question first to export the latest response.")
            return

        try:
            exports = export_latest_response(
                query=self.latest_query,
                route=self.latest_route,
                result=self.latest_result,
                scholarly_results=self.latest_scholarly_results,
            )
            self.write_output(SESSION_SEPARATOR)
            self.write_output(f"EXPORT LATEST RESPONSE\nMarkdown: {exports['markdown']}\nHTML: {exports['html']}\n")
            self.open_path(exports["html"])
        except Exception as exc:
            messagebox.showerror("Export Error", str(exc))

    def export_research_plan_ui(self) -> None:
        if not self.latest_research_plan:
            messagebox.showinfo("No Plan", "Generate a research plan first.")
            return

        try:
            exports = export_research_plan(self.latest_research_plan, topic_hint=self.latest_query or "research_plan")
            self.write_output(SESSION_SEPARATOR)
            self.write_output(f"EXPORT RESEARCH PLAN\nMarkdown: {exports['markdown']}\nHTML: {exports['html']}\n")
            self.open_path(exports["html"])
        except Exception as exc:
            messagebox.showerror("Export Error", str(exc))

    def export_literature_map_ui(self) -> None:
        if not self.latest_literature_map:
            messagebox.showinfo("No Literature Map", "Generate a literature map first.")
            return

        try:
            exports = export_literature_map(
                query=self.latest_query or self.latest_literature_map.active_query,
                literature_map=self.latest_literature_map,
            )
            self.write_output(SESSION_SEPARATOR)
            self.write_output(f"EXPORT LITERATURE MAP\nMarkdown: {exports['markdown']}\nHTML: {exports['html']}\n")
            self.open_path(exports["html"])
        except Exception as exc:
            messagebox.showerror("Export Error", str(exc))

    def build_research_pack_ui(self) -> None:
        if not self.latest_result or not self.latest_query or not self.latest_route:
            messagebox.showinfo("No Response", "Ask a question first to build a research pack.")
            return

        try:
            pack_dir = build_research_pack(
                query=self.latest_query,
                route=self.latest_route,
                result=self.latest_result,
                scholarly_results=self.latest_scholarly_results,
                literature_map=self.latest_literature_map,
                research_plan=self.latest_research_plan,
            )
            self.latest_pack_dir = pack_dir
            self.write_output(SESSION_SEPARATOR)
            self.write_output(f"BUILD RESEARCH PACK\nCreated pack: {pack_dir}\n")
            self.open_path(pack_dir / "index.html")
        except Exception as exc:
            messagebox.showerror("Research Pack Error", str(exc))

    # ------------------------------------------------------------------
    # MAIN ACTIONS
    # ------------------------------------------------------------------
    def ask_assistant(self) -> None:
        if not self.ensure_assistant_loaded():
            return

        user_input = self.input_entry.get("1.0", tk.END).strip()
        if not user_input:
            return

        self.input_entry.delete("1.0", tk.END)

        self.write_output(SESSION_SEPARATOR)
        self.write_output(f"USER QUERY\n{user_input}\n")
        self.write_output("_" * 100 + "\n")
        self.write_output("ASSISTANT RESPONSE\n")

        def task() -> None:
            try:
                route, result = self.assistant.handle_input(user_input)

                self.latest_query = user_input
                self.latest_route = route
                self.latest_result = result

                self.write_output(f"[Detected Type: {route}]\n\n")

                if route == "hypothesis":
                    self.write_output(self.format_hypothesis_result(result))
                elif route == "plan":
                    self.write_output(self.format_plan_result(result))
                    self.latest_research_plan = result
                else:
                    self.write_output(self.format_answer_result(result))

                self.refresh_trace()

                if self.auto_search_scholarly.get():
                    self.write_output("_" * 100 + "\n")
                    self.write_output("RELATED SCHOLARLY SEARCH RESULTS\n")
                    self.search_top_scholarly_articles(user_input)

            except Exception as exc:
                self.write_output(f"Assistant error: {exc}\n")
                messagebox.showerror("Assistant Error", str(exc))

        threading.Thread(target=task, daemon=True).start()

    def run_followups(self) -> None:

        if not self.ensure_assistant_loaded():
            return

        def task() -> None:
            try:
                result = self.assistant.suggest_follow_ups()
                text = []
                text.append(SESSION_SEPARATOR)
                text.append("FOLLOW-UP SUGGESTIONS\n")
                text.append(f"Topic Summary: {result.topic_summary}\n")
                text.append("\nSuggested Follow-Up Questions:\n")
                for item in result.suggested_follow_up_questions:
                    text.append(f"- {item}\n")
                text.append("\nSuggested Source Topics:\n")
                for item in result.suggested_source_topics:
                    text.append(f"- {item}\n")
                text.append("\nUnresolved Claims:\n")
                for item in result.unresolved_claims:
                    text.append(f"- {item}\n")

                self.write_output("".join(text))
                self.refresh_trace()
            except Exception as exc:
                self.write_output(f"Follow-up error: {exc}\n")
                messagebox.showerror("Follow-Up Error", str(exc))

        threading.Thread(target=task, daemon=True).start()

    def run_plan(self) -> None:

        if not self.ensure_assistant_loaded():
            return

        def task() -> None:
            try:
                result = self.assistant.generate_research_plan()
                self.latest_research_plan = result
                self.write_output(SESSION_SEPARATOR)
                self.write_output(self.format_plan_result(result))
                self.refresh_trace()
            except Exception as exc:
                self.write_output(f"Plan error: {exc}\n")
                messagebox.showerror("Plan Error", str(exc))

        threading.Thread(target=task, daemon=True).start()

    def run_literature_map(self) -> None:

        if not self.ensure_assistant_loaded():
            return

        query = simpledialog.askstring("Literature Map", "Enter query:")
        if not query:
            return

        def task() -> None:
            try:
                result = self.assistant.generate_literature_map(query.strip())
                self.latest_literature_map = result
                self.latest_query = query.strip()

                text = []
                text.append(SESSION_SEPARATOR)
                text.append("LITERATURE MAP\n")
                text.append(f"Active Query: {result.active_query}\n")

                text.append("\nTop Sources:\n")
                for source in result.top_sources:
                    text.append(f"- {source.source_file} | score={source.score}\n")
                    if source.title:
                        text.append(f"  Title: {source.title}\n")
                    text.append(f"  Topics: {', '.join(source.dominant_topics)}\n")
                    text.append(f"  Reason: {source.reason}\n")

                text.append("\nClusters:\n")
                for cluster in result.clusters:
                    text.append(f"- {cluster.cluster_name}\n")
                    text.append(f"  Sources: {', '.join(cluster.source_files)}\n")
                    text.append(f"  Top Terms: {', '.join(cluster.top_terms)}\n")
                    text.append(f"  Summary: {cluster.summary}\n")

                text.append("\nMajor Themes:\n")
                for theme in result.major_themes:
                    text.append(f"- {theme}\n")

                text.append("\nPossible Conflicts or Gaps:\n")
                for gap in result.possible_conflicts_or_gaps:
                    text.append(f"- {gap}\n")

                self.write_output("".join(text))
                self.refresh_trace()
            except Exception as exc:
                self.write_output(f"Literature map error: {exc}\n")
                messagebox.showerror("Literature Map Error", str(exc))

        threading.Thread(target=task, daemon=True).start()

    def run_evaluation(self) -> None:

        if not self.ensure_assistant_loaded():
            return

        def task() -> None:
            try:
                harness = EvaluationHarness(self.assistant)
                results = harness.run_all()
                failures = evaluate_regressions(results)
                run_record = save_eval_run(results)

                text = []
                text.append(SESSION_SEPARATOR)
                text.append("EVALUATION DASHBOARD\n")
                text.append(render_eval_dashboard(results))
                text.append("\n")
                text.append(f"\nSaved Run Timestamp: {run_record['timestamp']}\n")
                text.append(f"Average Score: {run_record['average_score']}\n")

                if failures:
                    text.append("\nRegression Failures:\n")
                    for failure in failures:
                        text.append(f"- {failure}\n")
                else:
                    text.append("\nAll regression checks passed.\n")

                self.write_output("".join(text))
                self.refresh_trace()
            except Exception as exc:
                self.write_output(f"Evaluation error: {exc}\n")
                messagebox.showerror("Evaluation Error", str(exc))

        threading.Thread(target=task, daemon=True).start()

    def inspect_retrieval(self) -> None:

        if not self.ensure_assistant_loaded():
            return

        query = simpledialog.askstring("Inspect Retrieval", "Enter query:")
        if not query:
            return

        def task() -> None:
            try:
                chunks = self.assistant.inspect_retrieved_chunks(query.strip())
                text = []
                text.append(SESSION_SEPARATOR)
                text.append("RETRIEVED CHUNKS\n")
                for i, chunk in enumerate(chunks, start=1):
                    text.append(f"\n--- Chunk {i} ---\n")
                    text.append(f"Source: {chunk['source']}\n")
                    text.append(f"Title: {chunk.get('title')}\n")
                    text.append(f"Year: {chunk.get('year')}\n")
                    text.append(f"DOI: {chunk.get('doi')}\n")
                    text.append(f"PMID: {chunk.get('pmid')}\n")
                    text.append(f"Page: {chunk.get('page_label')}\n")
                    text.append(f"Section: {chunk.get('section')}\n")
                    text.append(f"Preview:\n{chunk['preview']}\n")

                self.write_output("".join(text))
                self.refresh_trace()
            except Exception as exc:
                self.write_output(f"Inspect error: {exc}\n")
                messagebox.showerror("Inspect Error", str(exc))

        threading.Thread(target=task, daemon=True).start()

    # ------------------------------------------------------------------
    # FORMATTING
    # ------------------------------------------------------------------
    def format_answer_result(self, result) -> str:
        lines = []
        lines.append("Answer\n")
        lines.append(f"{result.answer}\n\n")
        lines.append(f"Detected Explanation Level: {result.explanation_level}\n")
        lines.append(f"Evidence Strength: {result.evidence_strength}\n")
        lines.append(f"Evidence Type: {result.evidence_type}\n")
        lines.append(f"Confidence: {result.confidence}\n\n")
        lines.append("Key Points:\n")
        for item in result.key_points:
            lines.append(f"- {item}\n")

        lines.append("\nLimitations:\n")
        if result.limitations:
            for item in result.limitations:
                lines.append(f"- {item}\n")
        else:
            lines.append("- None noted\n")

        lines.append("\nSources:\n")
        if result.cited_sources:
            for citation in result.cited_sources:
                lines.append(f"- File: {citation.source_file}\n")
                if getattr(citation, "title", None):
                    lines.append(f"  Title: {citation.title}\n")
                if getattr(citation, "authors", None):
                    lines.append(f"  Authors: {', '.join(citation.authors)}\n")
                if getattr(citation, "year", None):
                    lines.append(f"  Year: {citation.year}\n")
                if getattr(citation, "doi", None):
                    lines.append(f"  DOI: {citation.doi}\n")
                if getattr(citation, "pmid", None):
                    lines.append(f"  PMID: {citation.pmid}\n")
                if getattr(citation, "url", None):
                    lines.append(f"  URL: {citation.url}\n")
        else:
            lines.append("- No sources returned\n")

        lines.append("\n")
        return "".join(lines)

    def format_hypothesis_result(self, result) -> str:
        lines = []
        lines.append("Hypothesis Evaluation\n")
        lines.append(f"Hypothesis: {result.hypothesis}\n")
        lines.append(f"Verdict: {result.verdict}\n")
        lines.append(f"Evidence Strength: {result.evidence_strength}\n")
        lines.append(f"Evidence Type: {result.evidence_type}\n")
        lines.append(f"Confidence: {result.confidence}\n\n")

        lines.append("Supporting Evidence:\n")
        if result.supporting_evidence:
            for item in result.supporting_evidence:
                lines.append(f"- {item}\n")
        else:
            lines.append("- None found\n")

        lines.append("\nOpposing / Limiting Evidence:\n")
        if result.opposing_or_limiting_evidence:
            for item in result.opposing_or_limiting_evidence:
                lines.append(f"- {item}\n")
        else:
            lines.append("- None found\n")

        lines.append("\nEvidence Gaps:\n")
        if result.evidence_gaps:
            for item in result.evidence_gaps:
                lines.append(f"- {item}\n")
        else:
            lines.append("- None noted\n")

        lines.append(f"\nReasoning:\n{result.reasoning}\n\n")

        lines.append("Sources:\n")
        if result.cited_sources:
            for citation in result.cited_sources:
                lines.append(f"- File: {citation.source_file}\n")
                if getattr(citation, "title", None):
                    lines.append(f"  Title: {citation.title}\n")
                if getattr(citation, "authors", None):
                    lines.append(f"  Authors: {', '.join(citation.authors)}\n")
                if getattr(citation, "year", None):
                    lines.append(f"  Year: {citation.year}\n")
                if getattr(citation, "doi", None):
                    lines.append(f"  DOI: {citation.doi}\n")
                if getattr(citation, "pmid", None):
                    lines.append(f"  PMID: {citation.pmid}\n")
                if getattr(citation, "url", None):
                    lines.append(f"  URL: {citation.url}\n")
        else:
            lines.append("- No sources returned\n")

        lines.append("\n")
        return "".join(lines)

    def format_plan_result(self, result) -> str:
        lines = []
        lines.append("Research Plan\n")
        lines.append(f"Topic Summary: {result.topic_summary}\n\n")
        lines.append("Current Understanding:\n")
        for item in result.current_understanding:
            lines.append(f"- {item}\n")
        lines.append("\nKey Uncertainties:\n")
        for item in result.key_uncertainties:
            lines.append(f"- {item}\n")
        lines.append("\nRecommended Next Questions:\n")
        for item in result.recommended_next_questions:
            lines.append(f"- {item}\n")
        lines.append("\nRecommended Sources To Add:\n")
        for item in result.recommended_sources_to_add:
            lines.append(f"- {item}\n")
        lines.append("\nPractical Next Steps:\n")
        for item in result.practical_next_steps:
            lines.append(f"- {item}\n")
        lines.append("\n")
        return "".join(lines)

    def export_output_pdf_ui(self) -> None:
        body = self.output_text.get("1.0", tk.END).strip()

        if not body:
            messagebox.showinfo("No Output", "There is no output to export.")
            return

        file_path = filedialog.asksaveasfilename(
            title="Save PDF Report",
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
        )

        if not file_path:
            return

        try:
            export_text_to_pdf(
                output_path=Path(file_path),
                title="Scientific Research Assistant Report",
                body=body,
            )
            messagebox.showinfo("Export Complete", f"PDF saved to:\n{file_path}")
        except Exception as exc:
            messagebox.showerror("PDF Export Error", str(exc))

    # ------------------------------------------------------------------
    # TRACE / OUTPUT HELPERS
    # ------------------------------------------------------------------
    def show_clean_error(self, title: str, exc: Exception) -> None:
        message = str(exc)
        self.write_output(f"{title}: {message}\n")
        messagebox.showerror(title, message)


    def refresh_trace(self) -> None:
        if self.assistant is None:
            return
        trace = self.assistant.get_trace_text()
        self.trace_text.delete("1.0", tk.END)
        self.trace_text.insert(tk.END, trace)

    def write_output(self, text: str) -> None:
        def _append():
            self.output_text.insert(tk.END, text)
            self.output_text.see(tk.END)

        self.after(0, _append)

    def clear_output(self) -> None:
        self.output_text.delete("1.0", tk.END)


def main() -> None:
    app = ScientificAssistantDemo()
    app.mainloop()


if __name__ == "__main__":
    main()