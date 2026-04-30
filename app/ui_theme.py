import tkinter as tk
from tkinter import ttk


LIGHT_THEME = {
    "bg": "#F7F7F2",
    "panel": "#FFFFFF",
    "sidebar": "#F2F3EE",
    "text": "#1F2328",
    "muted": "#5B6470",
    "accent": "#2C7A7B",
    "accent_text": "#FFFFFF",
    "border": "#D8DCD4",
    "danger": "#C53030",
    "input_bg": "#FFFFFF",
    "tab_bg": "#ECEFE8",
    "selected_tab": "#FFFFFF",
}

DARK_THEME = {
    "bg": "#171A1C",
    "panel": "#1F2428",
    "sidebar": "#1C2023",
    "text": "#E8ECEF",
    "muted": "#A8B0B8",
    "accent": "#4FD1C5",
    "accent_text": "#0F1418",
    "border": "#323A40",
    "danger": "#FC8181",
    "input_bg": "#20262B",
    "tab_bg": "#242A2F",
    "selected_tab": "#1F2428",
}


def get_theme(use_dark: bool = False) -> dict:
    return DARK_THEME if use_dark else LIGHT_THEME


def apply_ttk_theme(root: tk.Misc, use_dark: bool = False) -> dict:
    colors = get_theme(use_dark)
    style = ttk.Style(root)

    try:
        style.theme_use("clam")
    except Exception:
        pass

    root.configure(bg=colors["bg"])

    style.configure(
        ".",
        background=colors["bg"],
        foreground=colors["text"],
        fieldbackground=colors["input_bg"],
        font=("Helvetica", 11),
    )

    style.configure("Sidebar.TFrame", background=colors["sidebar"])
    style.configure("Panel.TFrame", background=colors["panel"])
    style.configure("App.TFrame", background=colors["bg"])

    style.configure(
        "App.TButton",
        padding=(12, 8),
        foreground=colors["text"],
        background=colors["panel"],
        borderwidth=1,
        relief="flat",
        font=("Helvetica", 10),
    )
    style.map(
        "App.TButton",
        background=[("active", colors["accent"]), ("pressed", colors["accent"])],
        foreground=[
            ("active", colors["accent_text"]),
            ("pressed", colors["accent_text"]),
            ("disabled", colors["muted"]),
        ],
    )

    style.configure(
        "Primary.TButton",
        padding=(12, 8),
        foreground=colors["accent_text"],
        background=colors["accent"],
        borderwidth=0,
        relief="flat",
        font=("Helvetica", 10, "bold"),
    )
    style.map(
        "Primary.TButton",
        background=[("active", colors["accent"]), ("pressed", colors["accent"])],
        foreground=[
            ("active", colors["accent_text"]),
            ("pressed", colors["accent_text"]),
            ("disabled", colors["muted"]),
        ],
    )

    style.configure(
        "Danger.TButton",
        padding=(12, 8),
        foreground="#FFFFFF",
        background=colors["danger"],
        borderwidth=0,
        relief="flat",
        font=("Helvetica", 10, "bold"),
    )
    style.map(
        "Danger.TButton",
        background=[("active", colors["danger"]), ("pressed", colors["danger"])],
        foreground=[
            ("active", "#FFFFFF"),
            ("pressed", "#FFFFFF"),
            ("disabled", colors["muted"]),
        ],
    )

    style.configure("TNotebook", background=colors["bg"], borderwidth=0)
    style.configure(
        "TNotebook.Tab",
        background=colors["tab_bg"],
        foreground=colors["text"],
        padding=(12, 8),
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", colors["selected_tab"])],
        foreground=[("selected", colors["text"])],
    )

    style.configure(
        "TProgressbar",
        troughcolor=colors["sidebar"],
        background=colors["accent"],
    )

    return colors


def style_text_widget(widget: tk.Text, colors: dict) -> None:
    widget.configure(
        bg=colors["input_bg"],
        fg=colors["text"],
        insertbackground=colors["text"],
        selectbackground=colors["accent"],
        selectforeground=colors["accent_text"],
        relief="flat",
        bd=1,
        highlightthickness=1,
        highlightbackground=colors["border"],
        highlightcolor=colors["accent"],
        padx=10,
        pady=8,
        font=("Helvetica", 11),
    )


def style_listbox(widget: tk.Listbox, colors: dict) -> None:
    widget.configure(
        bg=colors["input_bg"],
        fg=colors["text"],
        selectbackground=colors["accent"],
        selectforeground=colors["accent_text"],
        relief="flat",
        bd=1,
        highlightthickness=1,
        highlightbackground=colors["border"],
        highlightcolor=colors["accent"],
        activestyle="none",
        font=("Helvetica", 10),
    )