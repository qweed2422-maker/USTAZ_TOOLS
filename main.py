"""USTAZ TOOLS — точка входа. Запуск: python main.py"""
from __future__ import annotations

import sqlite3
import tkinter.messagebox as messagebox

import customtkinter as ctk

import icons
import theme
from database import Database
from pages.dashboard import DashboardPage
from pages.groups import GroupsPage
from pages.randomizer import RandomizerPage
from pages.scoring import ScoringPage
from pages.students import StudentsPage
from pages.teams import TeamsPage
from pages.timer import TimerPage

# Пункты бокового меню: (ключ страницы, название, значок)
NAV = [
    ("dashboard", "Главная", "home"),
    ("groups", "Группы", "groups"),
    ("students", "Студенты", "students"),
    ("randomizer", "Randomizer", "dice"),
    ("teams", "Команды", "teams"),
    ("scoring", "Оценивание", "star"),
    ("timer", "Таймер", "timer"),
]

# Реализованные страницы. Новые разделы добавляются сюда по мере готовности.
PAGE_CLASSES = {
    "dashboard": DashboardPage,
    "groups": GroupsPage,
    "students": StudentsPage,
    "randomizer": RandomizerPage,
    "teams": TeamsPage,
    "scoring": ScoringPage,
    "timer": TimerPage,
}


class App(ctk.CTk):
    def __init__(self, db: Database) -> None:
        super().__init__()
        self.db = db
        self.pages: dict[str, theme.BasePage] = {}
        self.nav_items: dict[str, tuple] = {}   # ключ -> (полоска, кнопка, значок)
        self.theme_buttons: dict[str, ctk.CTkButton] = {}

        self.title("USTAZ TOOLS")
        self.geometry("1200x740")
        self.minsize(1060, 660)
        self.configure(fg_color=theme.BG)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_pages()
        self.show_page("dashboard")
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------ интерфейс
    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(self, width=208, fg_color=theme.SIDEBAR, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        logo = ctk.CTkFrame(sidebar, fg_color="transparent")
        logo.pack(anchor="w", padx=24, pady=(32, 28))
        ctk.CTkLabel(logo, text="USTAZ", font=theme.font(19, "bold"),
                     text_color=theme.TEXT).pack(side="left")
        ctk.CTkLabel(logo, text=" TOOLS", font=theme.font(19, "bold"),
                     text_color=theme.ACCENT).pack(side="left")

        for key, label, icon in NAV:
            row = ctk.CTkFrame(sidebar, fg_color="transparent", height=40)
            row.pack(fill="x", padx=(0, 12), pady=2)
            bar = ctk.CTkFrame(row, width=3, height=22, corner_radius=2,
                               fg_color=theme.SIDEBAR)
            bar.pack(side="left", padx=(0, 9))
            btn = ctk.CTkButton(
                row, text=f"  {label}", anchor="w", height=38, corner_radius=10,
                fg_color="transparent", hover_color=theme.SURFACE,
                text_color=theme.MUTED, font=theme.font(14, "bold"),
                image=icons.get(icon, theme.MUTED, 18), compound="left",
                command=lambda k=key: self.show_page(k),
            )
            btn.pack(side="left", fill="x", expand=True)
            self.nav_items[key] = (bar, btn, icon)

        ctk.CTkLabel(sidebar, text="v1.0", font=theme.font(12),
                     text_color=theme.MUTED).pack(side="bottom", anchor="w",
                                                  padx=24, pady=(0, 20))
        self._build_theme_switch(sidebar)

    def _build_theme_switch(self, sidebar) -> None:
        """Компактный сегментированный переключатель: Светлая | Тёмная."""
        box = ctk.CTkFrame(sidebar, fg_color=theme.SURFACE2, corner_radius=10,
                           border_width=1, border_color=theme.LINE, width=1, height=1)
        box.pack(side="bottom", fill="x", padx=18, pady=(0, 12))
        box.grid_columnconfigure((0, 1), weight=1, uniform="theme")
        for column, (mode, label, icon) in enumerate(
                (("light", "Светлая", "sun"), ("dark", "Тёмная", "moon"))):
            btn = ctk.CTkButton(
                box, text=f" {label}", width=10, height=28, corner_radius=8,
                font=theme.font(12, "bold"), compound="left", anchor="center",
                fg_color="transparent", hover_color=theme.SURFACE2_HOVER,
                text_color=theme.MUTED, image=icons.get(icon, theme.MUTED, 14),
                command=lambda m=mode: self.set_theme(m))
            btn.grid(row=0, column=column, sticky="ew", padx=3, pady=3)
            btn._theme_icon = icon
            self.theme_buttons[mode] = btn
        self._update_theme_switch()

    def _update_theme_switch(self) -> None:
        active_mode = theme.current_mode()
        for mode, btn in self.theme_buttons.items():
            active = mode == active_mode
            btn.configure(
                fg_color=theme.SURFACE if active else "transparent",
                hover_color=theme.SURFACE if active else theme.SURFACE2_HOVER,
                text_color=theme.TEXT if active else theme.MUTED,
                image=icons.get(btn._theme_icon, theme.ACCENT if active else theme.MUTED, 14))

    def _build_pages(self) -> None:
        self.content = ctk.CTkFrame(self, fg_color=theme.BG, corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        for key, cls in PAGE_CLASSES.items():
            page = cls(self.content, self.db, self)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[key] = page

    # ---------------------------------------------------------- навигация
    def show_page(self, key: str) -> None:
        if key not in self.pages:
            return
        for k, (bar, btn, icon) in self.nav_items.items():
            active = k == key
            bar.configure(fg_color=theme.ACCENT if active else theme.SIDEBAR)
            btn.configure(
                fg_color=theme.SURFACE if active else "transparent",
                text_color=theme.TEXT if active else theme.MUTED,
                image=icons.get(icon, theme.ACCENT if active else theme.MUTED, 18),
            )
        page = self.pages[key]
        page.refresh()
        page.tkraise()

    # ----------------------------------------------------------------- тема
    def set_theme(self, mode: str) -> None:
        """Переключает тему на лету и запоминает выбор в settings.json."""
        if mode not in theme.THEMES:
            return
        if mode != theme.current_mode():
            ctk.set_appearance_mode(mode)       # обновит все виджеты CustomTkinter
            theme.apply_tree_style(self)        # ttk-таблицы обновляем вручную
            for page in self.pages.values():
                page.apply_theme()
            self._update_theme_switch()
        theme.save_theme_mode(mode)

    def _on_close(self) -> None:
        self.db.close()
        self.destroy()


def main() -> None:
    ctk.set_appearance_mode(theme.load_theme_mode())
    try:
        db = Database()
    except (sqlite3.Error, OSError) as exc:
        messagebox.showerror("USTAZ TOOLS", f"Не удалось открыть базу данных:\n{exc}")
        return
    App(db).mainloop()


if __name__ == "__main__":
    main()
