"""Dashboard — приветствие, сводка, последние оценивания и быстрый доступ."""
from __future__ import annotations

import datetime as dt

import customtkinter as ctk

import icons
import theme
from theme import BasePage, make_button

WEEKDAYS = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля",
          "августа", "сентября", "октября", "ноября", "декабря"]

# (ключ в db.get_stats, подпись, цвет числа)
STATS = [
    ("students", "студентов", theme.TEXT),
    ("groups", "групп", theme.TEXT),
    ("total_points", "баллов", theme.ACCENT),
    ("evaluations", "оцениваний", theme.WARM),
]

# (ключ страницы, значок, название, описание)
QUICK_LINKS = [
    ("groups", "groups", "Группы", "Создание и редактирование"),
    ("students", "students", "Студенты", "Список, поиск и фильтры"),
    ("randomizer", "dice", "Randomizer", "Случайный выбор студента"),
    ("teams", "teams", "Команды", "Распределение на команды"),
    ("scoring", "star", "Оценивание", "Баллы и их история"),
    ("timer", "timer", "Таймер", "Отсчёт времени на занятии"),
]


def greeting(hour: int) -> str:
    if 5 <= hour < 12:
        return "Доброе утро"
    if 12 <= hour < 18:
        return "Добрый день"
    if 18 <= hour < 23:
        return "Добрый вечер"
    return "Доброй ночи"


class QuickLink(ctk.CTkFrame):
    """Строка быстрого доступа: подсвечивается при наведении, клик — переход."""

    def __init__(self, master, icon: str, title: str, desc: str, command) -> None:
        super().__init__(master, fg_color="transparent", corner_radius=12)
        self._command = command
        self.grid_columnconfigure(1, weight=1)

        parts = [
            ctk.CTkLabel(self, text="", width=24,
                         image=icons.get(icon, theme.ACCENT, 20)),
            ctk.CTkLabel(self, text=title, font=theme.font(15, "bold"),
                         text_color=theme.TEXT, anchor="w"),
            ctk.CTkLabel(self, text=desc, font=theme.font(12),
                         text_color=theme.MUTED, anchor="w"),
            ctk.CTkLabel(self, text="", width=16,
                         image=icons.get("chevron", theme.MUTED, 16)),
        ]
        parts[0].grid(row=0, column=0, rowspan=2, padx=(16, 12), pady=12)
        parts[1].grid(row=0, column=1, sticky="sw", pady=(10, 0))
        parts[2].grid(row=1, column=1, sticky="nw", pady=(0, 10))
        parts[3].grid(row=0, column=2, rowspan=2, padx=(8, 16))

        for widget in (self, *parts):
            widget.bind("<Enter>", self._enter, add="+")
            widget.bind("<Leave>", self._leave, add="+")
            widget.bind("<Button-1>", lambda _e: self._command(), add="+")

    def _enter(self, _event=None) -> None:
        self.configure(fg_color=theme.SURFACE)

    def _leave(self, _event=None) -> None:
        under = self.winfo_containing(*self.winfo_pointerxy())
        if under is not None and str(under).startswith(str(self)):
            return                      # курсор всё ещё внутри строки
        self.configure(fg_color="transparent")


class DashboardPage(BasePage):
    def __init__(self, master, db, app) -> None:
        super().__init__(master, db, app, "Добро пожаловать")
        self.body.grid_columnconfigure(0, weight=5)
        self.body.grid_columnconfigure(1, weight=3, minsize=320)
        self.body.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(self.body, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 36))
        left.grid_columnconfigure(0, weight=1)
        right = ctk.CTkFrame(self.body, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)

        self._build_stats(left)
        self._build_activity(left)
        self._build_quick_links(right)

    # ---------------------------------------------------------- построение
    def _build_stats(self, parent) -> None:
        strip = ctk.CTkFrame(parent, fg_color=theme.SURFACE, border_width=1, border_color=theme.LINE,
                             corner_radius=14, height=1)
        strip.grid(row=0, column=0, sticky="ew")
        self.value_labels: dict[str, ctk.CTkLabel] = {}

        for i, (key, caption, color) in enumerate(STATS):
            strip.grid_columnconfigure(i * 2, weight=1, uniform="stat")
            cell = ctk.CTkFrame(strip, fg_color="transparent", height=1)
            cell.grid(row=0, column=i * 2, sticky="nsew", padx=24, pady=20)
            value = ctk.CTkLabel(cell, text="0", font=theme.font(38, "bold"),
                                 text_color=color, anchor="w")
            value.pack(anchor="w")
            ctk.CTkLabel(cell, text=caption, font=theme.font(13),
                         text_color=theme.MUTED, anchor="w").pack(anchor="w")
            self.value_labels[key] = value
            if i < len(STATS) - 1:
                ctk.CTkFrame(strip, width=1, height=1, fg_color=theme.LINE
                             ).grid(row=0, column=i * 2 + 1, sticky="ns", pady=18)

    def _build_activity(self, parent) -> None:
        head = ctk.CTkFrame(parent, fg_color="transparent")
        head.grid(row=1, column=0, sticky="ew", pady=(34, 6))
        head.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(head, text="Последние оценивания", font=theme.font(17, "bold"),
                     text_color=theme.TEXT, anchor="w").grid(row=0, column=0, sticky="w")
        make_button(head, "Открыть", kind="ghost", width=90, height=30,
                    command=lambda: self.app.show_page("scoring")
                    ).grid(row=0, column=1, sticky="e")

        self.activity = ctk.CTkFrame(parent, fg_color="transparent")
        self.activity.grid(row=2, column=0, sticky="new")
        self.activity.grid_columnconfigure(0, weight=1)

    def _build_quick_links(self, parent) -> None:
        ctk.CTkLabel(parent, text="Быстрый доступ", font=theme.font(17, "bold"),
                     text_color=theme.TEXT, anchor="w"
                     ).grid(row=0, column=0, sticky="w", pady=(0, 8))
        for i, (key, icon, title, desc) in enumerate(QUICK_LINKS, start=1):
            QuickLink(parent, icon, title, desc,
                      lambda k=key: self.app.show_page(k)
                      ).grid(row=i, column=0, sticky="ew", pady=1)
        self.hint = ctk.CTkLabel(parent, text="", font=theme.font(13),
                                 text_color=theme.WARM, anchor="w",
                                 justify="left", wraplength=300)
        self.hint.grid(row=len(QUICK_LINKS) + 1, column=0, sticky="w", pady=(20, 0), padx=4)

    # ------------------------------------------------------------ обновление
    def refresh(self) -> None:
        now = dt.datetime.now()
        self.title_label.configure(text=greeting(now.hour))
        self.subtitle_label.configure(
            text=f"{WEEKDAYS[now.weekday()]}, {now.day} {MONTHS[now.month - 1]}")

        stats = self.db.get_stats()
        for key, label in self.value_labels.items():
            label.configure(text=str(stats[key]))

        if stats["groups"] == 0:
            self.hint.configure(text="Начните с создания учебной группы, затем добавьте студентов.")
        elif stats["students"] == 0:
            self.hint.configure(text="Группы созданы. Добавьте студентов в разделе «Студенты».")
        else:
            self.hint.configure(text="")

        self._fill_activity(self.db.get_recent_scores(6))

    def _fill_activity(self, rows: list[dict]) -> None:
        for widget in self.activity.winfo_children():
            widget.destroy()

        if not rows:
            ctk.CTkLabel(
                self.activity, text="Здесь появятся начисления и списания баллов.",
                font=theme.font(14), text_color=theme.MUTED, anchor="w",
            ).grid(row=0, column=0, sticky="w", pady=12)
            return

        for i, item in enumerate(rows):
            row = ctk.CTkFrame(self.activity, fg_color="transparent")
            row.grid(row=i * 2, column=0, sticky="ew")
            row.grid_columnconfigure(0, weight=1)
            points = item["points"]
            ctk.CTkLabel(row, text=item["full_name"], font=theme.font(15, "bold"),
                         text_color=theme.TEXT, anchor="w"
                         ).grid(row=0, column=0, sticky="sw", pady=(10, 0))
            ctk.CTkLabel(row, text=f'{item["group_name"]}  ·  {theme.format_timestamp(item["created_at"])}',
                         font=theme.font(12), text_color=theme.MUTED, anchor="w"
                         ).grid(row=1, column=0, sticky="nw", pady=(0, 10))
            ctk.CTkLabel(row, text=f"{points:+d}".replace("-", "−"),
                         font=theme.font(20, "bold"),
                         text_color=theme.ACCENT if points > 0 else theme.WARM
                         ).grid(row=0, column=1, rowspan=2, sticky="e", padx=(12, 4))
            if i < len(rows) - 1:
                ctk.CTkFrame(self.activity, height=1, fg_color=theme.LINE
                             ).grid(row=i * 2 + 1, column=0, sticky="ew")
