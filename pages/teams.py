"""Команды — случайное равномерное распределение студентов группы."""
from __future__ import annotations

import random

import customtkinter as ctk

import theme
from theme import BasePage, flat, make_button, make_entry, make_icon_button, make_option, plural

STUDENT_FORMS = ("студент", "студента", "студентов")
TEAM_FORMS = ("команда", "команды", "команд")
NO_GROUPS = "Нет групп"

# Спокойные цвета для различения команд
TEAM_COLORS = [theme.ACCENT, theme.WARM, ("#5F7FB8", "#8FA9E8"), ("#A66E94", "#C98FB5"),
               ("#85913F", "#B7C56B"), ("#B9766C", "#D98B84")]


class TeamsPage(BasePage):
    def __init__(self, master, db, app) -> None:
        super().__init__(master, db, app, "Команды",
                         "Случайное распределение студентов группы")
        self._groups: dict[str, int] = {}
        self._result_group: str | None = None
        self.body.grid_columnconfigure(0, weight=1)
        self.body.grid_rowconfigure(2, weight=1)

        # --- горизонтальная панель настроек
        bar = ctk.CTkFrame(self.body, fg_color=theme.SURFACE, border_width=1, border_color=theme.LINE,
                             corner_radius=14, height=1)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_columnconfigure(2, weight=1)

        self.group_menu = make_option(bar, [NO_GROUPS], width=230,
                                      command=lambda _v: self._on_group_change())
        self.group_menu.grid(row=0, column=0, padx=(16, 24), pady=14)

        stepper = flat(bar)
        stepper.grid(row=0, column=1, pady=14)
        ctk.CTkLabel(stepper, text="Команд:", font=theme.font(14), text_color=theme.MUTED
                     ).pack(side="left", padx=(0, 10))
        make_icon_button(stepper, "minus", lambda: self._step(-1), size=40, color=theme.TEXT,
                         fg_color=theme.SURFACE2, hover=theme.SURFACE2_HOVER
                         ).pack(side="left")
        self.count_entry = make_entry(stepper, width=70, justify="center")
        self.count_entry.configure(font=theme.font(18, "bold"))
        self.count_entry.insert(0, "2")
        self.count_entry.pack(side="left", padx=6)
        self.count_entry.bind("<Return>", lambda _e: self._distribute())
        make_icon_button(stepper, "plus", lambda: self._step(1), size=40, color=theme.TEXT,
                         fg_color=theme.SURFACE2, hover=theme.SURFACE2_HOVER
                         ).pack(side="left")

        self.run_btn = make_button(bar, "Распределить", self._distribute, icon="teams",
                                   width=210, height=44)
        self.run_btn.grid(row=0, column=3, padx=16, pady=14)

        # --- строка состояния: подсказка или ошибка
        self.status_label = ctk.CTkLabel(self.body, text="", font=theme.font(13),
                                         text_color=theme.MUTED, anchor="w")
        self.status_label.grid(row=1, column=0, sticky="w", padx=4, pady=(8, 0))

        # --- результат
        self.results = ctk.CTkScrollableFrame(
            self.body, fg_color="transparent",
            scrollbar_button_color=theme.SCROLL,
            scrollbar_button_hover_color=theme.SCROLL_HOVER)
        self.results.grid(row=2, column=0, sticky="nsew", pady=(4, 0))
        self._show_placeholder()

    # ------------------------------------------------------------ данные
    def refresh(self) -> None:
        groups = self.db.get_groups()
        self._groups = {g["name"]: g["id"] for g in groups}
        names = list(self._groups) or [NO_GROUPS]
        current = self.group_menu.get()
        self.group_menu.configure(values=names)
        self.group_menu.set(current if current in self._groups else names[0])
        if self._result_group is not None and self._result_group not in self._groups:
            self._show_placeholder()
        self._update_info()

    def _group_id(self) -> int | None:
        return self._groups.get(self.group_menu.get())

    def _students_count(self) -> int:
        gid = self._group_id()
        return len(self.db.get_students(group_id=gid)) if gid is not None else 0

    def _set_status(self, text: str, error: bool = False) -> None:
        self.status_label.configure(text=text,
                                    text_color=theme.DANGER if error else theme.MUTED)

    def _update_info(self) -> None:
        if not self._groups:
            self._set_status("Сначала создайте группу и добавьте студентов.")
            return
        total = self._students_count()
        if total:
            self._set_status(f"В группе {total} {plural(total, STUDENT_FORMS)}. "
                             f"Максимум команд: {total}.")
        else:
            self._set_status("В этой группе пока нет студентов.")

    def _on_group_change(self) -> None:
        if self._result_group is not None and self.group_menu.get() != self._result_group:
            self._show_placeholder()        # прежний результат относился к другой группе
        self._update_info()

    def _step(self, delta: int) -> None:
        try:
            value = int(self.count_entry.get().strip())
        except ValueError:
            value = 2
        upper = max(self._students_count(), 2)
        value = min(max(value + delta, 2), upper)
        self.count_entry.delete(0, "end")
        self.count_entry.insert(0, str(value))

    # -------------------------------------------------------- распределение
    def _distribute(self) -> None:
        gid = self._group_id()
        if gid is None:
            self._error("Сначала создайте группу в разделе «Группы».")
            return
        students = self.db.get_students(group_id=gid)
        if not students:
            self._error("В выбранной группе нет студентов.")
            return
        try:
            count = int(self.count_entry.get().strip())
        except ValueError:
            self._error("Введите количество команд числом.")
            return
        if count < 2:
            self._error("Нужно минимум 2 команды.")
            return
        if count > len(students):
            self._error(f"Команд не может быть больше, чем студентов "
                        f"({len(students)}).")
            return

        names = [s["full_name"] for s in students]
        random.shuffle(names)
        # раздаём по кругу: размеры команд различаются не более чем на 1
        teams = [sorted(names[i::count], key=str.casefold) for i in range(count)]
        group_name = self.group_menu.get()
        self._render_teams(teams)
        self._result_group = group_name
        self.subtitle_label.configure(
            text=f"{group_name}  ·  {len(students)} {plural(len(students), STUDENT_FORMS)}"
                 f"  ·  {count} {plural(count, TEAM_FORMS)}")
        self.run_btn.configure(text="Перемешать заново")
        self._update_info()

    def _error(self, text: str) -> None:
        self._set_status(text, error=True)

    # ------------------------------------------------------------ вывод
    def _clear_results(self) -> None:
        for widget in self.results.winfo_children():
            widget.destroy()

    def _show_placeholder(self) -> None:
        self._clear_results()
        self._result_group = None
        self.subtitle_label.configure(text="Случайное распределение студентов группы")
        self.run_btn.configure(text="Распределить")
        ctk.CTkLabel(
            self.results,
            text="Выберите группу, укажите количество команд\nи нажмите «Распределить».",
            font=theme.font(16), text_color=theme.MUTED, justify="left", anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=8, pady=24)

    def _render_teams(self, teams: list[list[str]]) -> None:
        self._clear_results()
        n = len(teams)
        cols = n if n <= 3 else 2 if n == 4 else 3
        for c in range(3):
            self.results.grid_columnconfigure(
                c, weight=1 if c < cols else 0, uniform="team" if c < cols else "")
        for i, members in enumerate(teams):
            self._build_card(i, members, cols)

    def _build_card(self, index: int, members: list[str], cols: int) -> None:
        color = TEAM_COLORS[index % len(TEAM_COLORS)]
        wrap = 230 if cols >= 3 else 330
        card = ctk.CTkFrame(self.results, fg_color=theme.SURFACE, border_width=1, border_color=theme.LINE,
                             corner_radius=16, height=1)
        card.grid(row=index // cols, column=index % cols, sticky="nsew", padx=6, pady=6)
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkFrame(card, height=4, corner_radius=2, fg_color=color
                     ).grid(row=0, column=0, sticky="ew", padx=22, pady=(20, 0))
        head = flat(card)
        head.grid(row=1, column=0, sticky="ew", padx=22, pady=(12, 6))
        head.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(head, text=f"Команда {index + 1}", font=theme.font(24, "bold"),
                     text_color=color, anchor="w").grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(head, text=str(len(members)), font=theme.font(15, "bold"),
                     text_color=theme.MUTED).grid(row=0, column=1, sticky="e")

        for row, name in enumerate(members, start=2):
            ctk.CTkLabel(card, text=name, font=theme.font(19), text_color=theme.TEXT,
                         anchor="w", justify="left", wraplength=wrap
                         ).grid(row=row, column=0, sticky="w", padx=22,
                                pady=(3, 18 if row == len(members) + 1 else 3))
