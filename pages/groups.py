"""Группы — создание, переименование, удаление. Группы показаны карточками."""
from __future__ import annotations

import customtkinter as ctk

import theme
from database import DatabaseError
from dialogs import FormDialog, ask_confirm, show_info
from theme import BasePage, flat, make_button, make_entry, make_icon_button, plural

COLUMNS = 3
STUDENT_FORMS = ("студент", "студента", "студентов")
GROUP_FORMS = ("группа", "группы", "групп")


class GroupsPage(BasePage):
    def __init__(self, master, db, app) -> None:
        super().__init__(master, db, app, "Группы")
        self.body.grid_columnconfigure(0, weight=1)
        self.body.grid_rowconfigure(2, weight=1)

        # --- строка создания группы
        bar = ctk.CTkFrame(self.body, fg_color=theme.SURFACE, border_width=1, border_color=theme.LINE,
                             corner_radius=14, height=1)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_columnconfigure(0, weight=1)
        self.name_entry = make_entry(bar, "Название новой группы, например ИС-21")
        self.name_entry.grid(row=0, column=0, sticky="ew", padx=(16, 10), pady=14)
        self.name_entry.bind("<Return>", lambda _e: self._add_group())
        make_button(bar, "Создать группу", self._add_group, icon="plus",
                    width=180).grid(row=0, column=1, padx=(0, 16))

        self.error = ctk.CTkLabel(self.body, text="", font=theme.font(13),
                                  text_color=theme.DANGER, anchor="w")
        self.error.grid(row=1, column=0, sticky="w", pady=(8, 0), padx=4)

        # --- сетка карточек
        self.list = ctk.CTkScrollableFrame(
            self.body, fg_color="transparent",
            scrollbar_button_color=theme.SCROLL,
            scrollbar_button_hover_color=theme.SCROLL_HOVER)
        self.list.grid(row=2, column=0, sticky="nsew", pady=(4, 0))
        self.list.grid_columnconfigure(tuple(range(COLUMNS)), weight=1, uniform="group")

    # ------------------------------------------------------------ данные
    def refresh(self) -> None:
        groups = self.db.get_groups()
        total = len(groups)
        self.subtitle_label.configure(
            text=f"{total} {plural(total, GROUP_FORMS)}" if total
            else "Создайте первую группу, чтобы добавлять студентов")
        self._fill(groups)

    def _fill(self, groups: list[dict]) -> None:
        for widget in self.list.winfo_children():
            widget.destroy()

        if not groups:
            ctk.CTkLabel(
                self.list, text="Групп пока нет.\nВведите название выше и нажмите «Создать группу».",
                font=theme.font(15), text_color=theme.MUTED, justify="left", anchor="w",
            ).grid(row=0, column=0, columnspan=COLUMNS, sticky="w", padx=8, pady=24)
            return
        for i, group in enumerate(groups):
            self._build_card(i, group)

    def _build_card(self, index: int, group: dict) -> None:
        count = group["students_count"]
        card = ctk.CTkFrame(self.list, fg_color=theme.SURFACE, border_width=1, border_color=theme.LINE,
                             corner_radius=14, height=1)
        card.grid(row=index // COLUMNS, column=index % COLUMNS,
                  sticky="nsew", padx=6, pady=6)
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(card, text=group["name"], font=theme.font(18, "bold"),
                     text_color=theme.TEXT, anchor="w", justify="left", wraplength=200
                     ).grid(row=0, column=0, sticky="w", padx=20, pady=(18, 0))

        counter = flat(card)
        counter.grid(row=1, column=0, sticky="w", padx=20, pady=(6, 0))
        ctk.CTkLabel(counter, text=str(count), font=theme.font(34, "bold"),
                     text_color=theme.ACCENT if count else theme.MUTED
                     ).pack(side="left")
        ctk.CTkLabel(counter, text=f" {plural(count, STUDENT_FORMS)}",
                     font=theme.font(13), text_color=theme.MUTED
                     ).pack(side="left", anchor="s", pady=(0, 8))

        actions = flat(card)
        actions.grid(row=2, column=0, sticky="e", padx=10, pady=(2, 10))
        make_icon_button(actions, "edit", lambda g=group: self._rename(g)
                         ).pack(side="left", padx=2)
        make_icon_button(actions, "trash", lambda g=group: self._delete(g),
                         hover=theme.DANGER_SOFT).pack(side="left", padx=2)

    # ---------------------------------------------------------- действия
    def _add_group(self) -> None:
        try:
            self.db.add_group(self.name_entry.get())
        except DatabaseError as exc:
            self.error.configure(text=str(exc))
            return
        self.error.configure(text="")
        self.name_entry.delete(0, "end")
        self.refresh()

    def _rename(self, group: dict) -> None:
        FormDialog(
            self, "Переименовать группу",
            submit=lambda name, _gid: self.db.rename_group(group["id"], name),
            name_label="Название группы", name_value=group["name"],
        ).show()
        self.refresh()

    def _delete(self, group: dict) -> None:
        count = group["students_count"]
        if count:
            show_info(
                self, "Группу нельзя удалить",
                f"В группе «{group['name']}» {count} {plural(count, STUDENT_FORMS)}. "
                "Сначала переведите их в другую группу или удалите в разделе «Студенты».")
            return
        if not ask_confirm(self, "Удаление группы",
                           f"Удалить группу «{group['name']}»? Это действие нельзя отменить."):
            return
        try:
            self.db.delete_group(group["id"])
        except DatabaseError as exc:
            show_info(self, "Не удалось удалить", str(exc))
        self.refresh()
