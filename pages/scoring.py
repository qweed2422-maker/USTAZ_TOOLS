"""Оценивание — начисление и снятие баллов, текущий результат и история."""
from __future__ import annotations

from tkinter import ttk

import customtkinter as ctk

import theme
from database import DatabaseError
from dialogs import show_info
from theme import BasePage, flat, make_button, make_entry, make_option

NO_GROUPS = "Нет групп"
POINT_STEPS = (1, 2, 3, 5)


def fmt(n: int) -> str:
    return str(n).replace("-", "−")


def fmt_signed(n: int) -> str:
    return f"{n:+d}".replace("-", "−")


class ScoringPage(BasePage):
    def __init__(self, master, db, app) -> None:
        super().__init__(master, db, app, "Оценивание", "Начисление баллов и история")
        theme.apply_tree_style(self)
        self._groups: dict[str, int] = {}
        self._rows: dict[int, dict] = {}       # студенты выбранной группы
        self._selected: int | None = None
        self._delta_job = None

        self.body.grid_columnconfigure(1, weight=1)
        self.body.grid_rowconfigure(0, weight=1)
        self._build_left()
        self._build_right()
        self._show_student()

    # ---------------------------------------------------------- построение
    def _build_left(self) -> None:
        left = ctk.CTkFrame(self.body, fg_color=theme.SURFACE, border_width=1, border_color=theme.LINE,
                             corner_radius=16,
                            width=330, height=1)
        left.grid(row=0, column=0, sticky="ns")
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(2, weight=1)

        self.group_menu = make_option(left, [NO_GROUPS], width=290,
                                      command=lambda _v: self._on_group_change())
        self.group_menu.grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 0))
        self.search_entry = make_entry(left, "Поиск студента", width=290)
        self.search_entry.grid(row=1, column=0, columnspan=2, padx=20, pady=(10, 0))
        self.search_entry.bind("<KeyRelease>", lambda _e: self._load_students())

        self.student_tree = ttk.Treeview(left, columns=("name", "score"), show="headings",
                                         style="Ustaz.Treeview", selectmode="browse")
        self.student_tree.heading("name", text="СТУДЕНТ", anchor="w")
        self.student_tree.heading("score", text="БАЛЛЫ", anchor="e")
        self.student_tree.column("name", anchor="w", width=190, stretch=True)
        self.student_tree.column("score", anchor="e", width=70, stretch=False)
        self.student_tree.grid(row=2, column=0, sticky="nsew", padx=(12, 0), pady=(10, 12))
        scrollbar = ctk.CTkScrollbar(left, command=self.student_tree.yview,
                                     fg_color="transparent", button_color=theme.SCROLL,
                                     button_hover_color=theme.SCROLL_HOVER)
        scrollbar.grid(row=2, column=1, sticky="ns", padx=(2, 6), pady=(10, 12))
        self.student_tree.configure(yscrollcommand=scrollbar.set)
        self.student_tree.bind("<<TreeviewSelect>>", self._on_select)

    def _build_right(self) -> None:
        right = flat(self.body)
        right.grid(row=0, column=1, sticky="nsew", padx=(24, 0))
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(3, weight=1)

        # --- текущий результат
        card = ctk.CTkFrame(right, fg_color=theme.SURFACE, border_width=1, border_color=theme.LINE,
                             corner_radius=16, height=1)
        card.grid(row=0, column=0, sticky="ew")
        card.grid_columnconfigure(0, weight=1)
        self.name_label = ctk.CTkLabel(card, text="", font=theme.font(22, "bold"),
                                       text_color=theme.TEXT, anchor="w", justify="left",
                                       wraplength=520)
        self.name_label.grid(row=0, column=0, sticky="w", padx=28, pady=(22, 0))
        self.group_label = ctk.CTkLabel(card, text="", font=theme.font(14),
                                        text_color=theme.MUTED, anchor="w")
        self.group_label.grid(row=1, column=0, sticky="w", padx=28)

        score_row = flat(card)
        score_row.grid(row=2, column=0, sticky="w", padx=28, pady=(2, 0))
        self.score_label = ctk.CTkLabel(score_row, text="—", font=theme.font(76, "bold"),
                                        text_color=theme.MUTED)
        self.score_label.pack(side="left")
        self.delta_label = ctk.CTkLabel(score_row, text="", font=theme.font(30, "bold"))
        self.delta_label.pack(side="left", padx=(18, 0), anchor="s", pady=(0, 16))

        self.bar = ctk.CTkProgressBar(card, height=8, corner_radius=4,
                                      fg_color=theme.TRACK, progress_color=theme.ACCENT)
        self.bar.set(0)
        self.bar.grid(row=3, column=0, sticky="ew", padx=28)
        self.leader_label = ctk.CTkLabel(card, text="", font=theme.font(13),
                                         text_color=theme.MUTED, anchor="w")
        self.leader_label.grid(row=4, column=0, sticky="w", padx=28, pady=(8, 20))

        # --- кнопки баллов
        buttons = flat(right)
        buttons.grid(row=1, column=0, sticky="ew", pady=(16, 0))
        buttons.grid_columnconfigure(tuple(range(5)), weight=1, uniform="pts")
        self.plus_buttons: list[ctk.CTkButton] = []
        for i, points in enumerate(POINT_STEPS):
            btn = make_button(buttons, f"+{points}", lambda p=points: self._award(p),
                              width=10, height=64)
            btn.configure(font=theme.font(24, "bold"))
            btn.grid(row=0, column=i, sticky="ew", padx=(0, 8))
            self.plus_buttons.append(btn)
        self.minus_button = make_button(buttons, "−1", lambda: self._award(-1),
                                        kind="secondary", width=10, height=64)
        self.minus_button.configure(font=theme.font(24, "bold"))
        self.minus_button.grid(row=0, column=4, sticky="ew")

        # --- история
        ctk.CTkLabel(right, text="История", font=theme.font(17, "bold"),
                     text_color=theme.TEXT, anchor="w"
                     ).grid(row=2, column=0, sticky="w", pady=(22, 8))
        panel = ctk.CTkFrame(right, fg_color=theme.SURFACE, border_width=1, border_color=theme.LINE,
                             corner_radius=16, height=1)
        panel.grid(row=3, column=0, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(0, weight=1)

        self.history_tree = ttk.Treeview(panel, columns=("when", "points"), show="headings",
                                         style="Ustaz.Treeview", selectmode="none")
        self.history_tree.heading("when", text="ДАТА И ВРЕМЯ", anchor="w")
        self.history_tree.heading("points", text="БАЛЛЫ", anchor="e")
        self.history_tree.column("when", anchor="w", stretch=True, width=200)
        self.history_tree.column("points", anchor="e", stretch=False, width=100)
        self._style_history_tags()
        self.history_tree.grid(row=0, column=0, sticky="nsew", padx=(10, 0), pady=10)
        self.history_scroll = ctk.CTkScrollbar(
            panel, command=self.history_tree.yview, fg_color="transparent",
            button_color=theme.SCROLL, button_hover_color=theme.SCROLL_HOVER)
        self.history_scroll.grid(row=0, column=1, sticky="ns", padx=(2, 6), pady=10)
        self.history_tree.configure(yscrollcommand=self.history_scroll.set)
        self.history_empty = ctk.CTkLabel(panel, text="", font=theme.font(14),
                                          text_color=theme.MUTED, justify="center")

    def _style_history_tags(self) -> None:
        self.history_tree.tag_configure("plus", foreground=theme.resolve(theme.ACCENT))
        self.history_tree.tag_configure("minus", foreground=theme.resolve(theme.WARM))

    def apply_theme(self) -> None:
        self._style_history_tags()

    # ------------------------------------------------------------ данные
    def refresh(self) -> None:
        groups = self.db.get_groups()
        self._groups = {g["name"]: g["id"] for g in groups}
        names = list(self._groups) or [NO_GROUPS]
        current = self.group_menu.get()
        self.group_menu.configure(values=names)
        self.group_menu.set(current if current in self._groups else names[0])
        self._load_students()

    def _group_id(self) -> int | None:
        return self._groups.get(self.group_menu.get())

    def _on_group_change(self) -> None:
        self._selected = None
        self.search_entry.delete(0, "end")
        self._load_students()

    def _load_students(self) -> None:
        gid = self._group_id()
        rows = self.db.get_students_with_totals(gid) if gid is not None else []
        self._rows = {r["id"]: r for r in rows}
        query = " ".join(self.search_entry.get().split()).casefold()
        shown = [r for r in rows if query in r["full_name"].casefold()]

        self.student_tree.delete(*self.student_tree.get_children())
        for r in shown:
            self.student_tree.insert("", "end", iid=str(r["id"]),
                                     values=(r["full_name"], fmt(r["total"])))
        # выбранный студент остаётся активным, только если он виден в списке
        if self._selected not in {r["id"] for r in shown}:
            self._selected = None
        else:
            self.student_tree.selection_set(str(self._selected))
            self.student_tree.see(str(self._selected))
        self._show_student()

    def _on_select(self, _event=None) -> None:
        selection = self.student_tree.selection()
        if selection:
            self._selected = int(selection[0])
            self._show_student()

    # ------------------------------------------------------------ вид
    def _placeholder_text(self) -> str:
        if not self._groups:
            return "Сначала создайте группу и добавьте студентов."
        if not self._rows:
            return "В этой группе пока нет студентов."
        if not self.student_tree.get_children():
            return "Никого не найдено. Измените запрос поиска."
        return "Выберите студента в списке слева."

    def _show_student(self) -> None:
        sid = self._selected
        if self._delta_job is not None:
            self.after_cancel(self._delta_job)
        self._clear_flash()
        if sid is None or sid not in self._rows:
            self.name_label.configure(text=self._placeholder_text(), text_color=theme.MUTED,
                                      font=theme.font(18))
            self.group_label.configure(text="")
            self.score_label.configure(text="—", text_color=theme.MUTED)
            self.bar.grid_remove()
            self.leader_label.configure(text="")
            self._set_buttons(False)
            self._fill_history(None)
            return
        row = self._rows[sid]
        self.name_label.configure(text=row["full_name"], text_color=theme.TEXT,
                                  font=theme.font(22, "bold"))
        self.group_label.configure(text=self.group_menu.get())
        self._set_score(row["total"])
        self._set_buttons(True)
        self._fill_history(sid)

    def _set_score(self, total: int) -> None:
        color = theme.ACCENT if total > 0 else theme.WARM if total < 0 else theme.TEXT
        self.score_label.configure(text=fmt(total), text_color=color)
        leader = max((r["total"] for r in self._rows.values()), default=0)
        if leader > 0:
            self.bar.grid()
            self.bar.set(max(total, 0) / leader)
            self.leader_label.configure(
                text="Лидер группы" if total == leader else f"Лидер группы — {leader}")
        else:
            self.bar.grid_remove()
            self.leader_label.configure(text="")

    def _set_buttons(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        for btn in self.plus_buttons:
            btn.configure(state=state,
                          fg_color=theme.ACCENT if enabled else theme.SURFACE2,
                          text_color=theme.ACCENT_TEXT if enabled else theme.DISABLED)
        self.minus_button.configure(state=state,
                                    text_color=theme.WARM if enabled else theme.DISABLED)

    def _fill_history(self, student_id: int | None) -> None:
        self.history_tree.delete(*self.history_tree.get_children())
        history = self.db.get_history(student_id) if student_id is not None else []
        for item in history:
            points = item["points"]
            self.history_tree.insert(
                "", "end", values=(theme.format_timestamp(item["created_at"]), fmt_signed(points)),
                tags=("plus" if points > 0 else "minus",))
        if history:
            self.history_empty.grid_remove()
            self.history_tree.grid()
            self.history_scroll.grid()
        else:
            self.history_tree.grid_remove()
            self.history_scroll.grid_remove()
            self.history_empty.configure(
                text="Начислений пока нет." if student_id is not None
                else "Выберите студента, чтобы увидеть историю.")
            self.history_empty.grid(row=0, column=0, columnspan=2)

    def _flash(self, points: int) -> None:
        """Короткая подсказка рядом с результатом: +3 / −1."""
        if self._delta_job is not None:
            self.after_cancel(self._delta_job)
        self.delta_label.configure(text=fmt_signed(points),
                                   text_color=theme.ACCENT if points > 0 else theme.WARM)
        self._delta_job = self.after(1400, self._clear_flash)

    def _clear_flash(self) -> None:
        self._delta_job = None
        self.delta_label.configure(text="")

    # ----------------------------------------------------------- действия
    def _award(self, points: int) -> None:
        sid = self._selected
        if sid is None or sid not in self._rows:
            return
        try:
            total = self.db.add_score(sid, points)
        except DatabaseError as exc:
            show_info(self, "Не удалось сохранить", str(exc))
            self.refresh()
            return
        self._rows[sid]["total"] = total
        iid = str(sid)
        if self.student_tree.exists(iid):
            self.student_tree.set(iid, "score", fmt(total))
        self._set_score(total)
        self._fill_history(sid)
        self._flash(points)
