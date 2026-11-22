"""Студенты — компактный список с поиском, фильтром по группе и управлением."""
from __future__ import annotations

from tkinter import ttk

import customtkinter as ctk

import theme
from database import DatabaseError
from dialogs import FormDialog, ask_confirm, show_info
from theme import BasePage, flat, make_button, make_entry, make_option, plural

ALL_GROUPS = "Все группы"
STUDENT_FORMS = ("студент", "студента", "студентов")


class StudentsPage(BasePage):
    def __init__(self, master, db, app) -> None:
        super().__init__(master, db, app, "Студенты")
        theme.apply_tree_style(self)
        self._groups: dict[str, int] = {}       # название группы -> id
        self._search_job = None
        self.body.grid_columnconfigure(0, weight=1)
        self.body.grid_rowconfigure(1, weight=1)

        # --- панель поиска и фильтра
        toolbar = flat(self.body)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.grid_columnconfigure(0, weight=1)

        self.search_entry = make_entry(toolbar, "Поиск по ФИО")
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.search_entry.bind("<KeyRelease>", self._on_search)
        self.filter_menu = make_option(toolbar, [ALL_GROUPS], width=210,
                                       command=lambda _v: self._load())
        self.filter_menu.grid(row=0, column=1)
        make_button(toolbar, "Добавить студента", self._add, icon="plus",
                    width=200).grid(row=0, column=2, padx=(10, 0))

        # --- список
        panel = ctk.CTkFrame(self.body, fg_color=theme.SURFACE, border_width=1, border_color=theme.LINE,
                             corner_radius=14, height=1)
        panel.grid(row=1, column=0, sticky="nsew", pady=(16, 0))
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(panel, columns=("name", "group"), show="headings",
                                 style="Ustaz.Treeview", selectmode="browse")
        self.tree.heading("name", text="ФИО", anchor="w")
        self.tree.heading("group", text="ГРУППА", anchor="w")
        self.tree.column("name", anchor="w", stretch=True, minwidth=200)
        self.tree.column("group", anchor="w", stretch=False, width=190)
        self.tree.grid(row=0, column=0, sticky="nsew", padx=(10, 0), pady=10)
        self.scrollbar = ctk.CTkScrollbar(
            panel, command=self.tree.yview, fg_color="transparent",
            button_color=theme.SCROLL, button_hover_color=theme.SCROLL_HOVER)
        self.scrollbar.grid(row=0, column=1, sticky="ns", padx=(2, 6), pady=10)
        self.tree.configure(yscrollcommand=self.scrollbar.set)

        self.empty_label = ctk.CTkLabel(panel, text="", font=theme.font(15),
                                        text_color=theme.MUTED, justify="center")

        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._update_buttons())
        self.tree.bind("<Double-1>", self._on_double_click)
        self.tree.bind("<Delete>", lambda _e: self._delete())

        # --- нижняя панель действий
        bottom = flat(self.body)
        bottom.grid(row=2, column=0, sticky="ew", pady=(14, 0))
        bottom.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(bottom, text="Выберите студента в списке. Двойной щелчок — редактирование.",
                     font=theme.font(13), text_color=theme.MUTED, anchor="w"
                     ).grid(row=0, column=0, sticky="w")
        self.delete_btn = make_button(bottom, "Удалить", self._delete, kind="secondary",
                                      icon="trash", width=120, state="disabled",
                                      text_color_disabled=theme.DISABLED)
        self.delete_btn.grid(row=0, column=1, padx=(0, 10))
        self.edit_btn = make_button(bottom, "Редактировать", self._edit, kind="secondary",
                                    icon="edit", width=170, state="disabled",
                                    text_color_disabled=theme.DISABLED)
        self.edit_btn.grid(row=0, column=2)

    # ------------------------------------------------------------ данные
    def refresh(self) -> None:
        groups = self.db.get_groups()
        self._groups = {g["name"]: g["id"] for g in groups}
        current = self.filter_menu.get()
        self.filter_menu.configure(values=[ALL_GROUPS, *self._groups])
        self.filter_menu.set(current if current in self._groups else ALL_GROUPS)
        self._load()

    def _filter_group_id(self) -> int | None:
        return self._groups.get(self.filter_menu.get())

    def _selected_id(self) -> int | None:
        selection = self.tree.selection()
        return int(selection[0]) if selection else None

    def _load(self) -> None:
        keep = self._selected_id()
        rows = self.db.get_students(self.search_entry.get(), self._filter_group_id())
        total = self.db.get_stats()["students"]

        self.tree.delete(*self.tree.get_children())
        for row in rows:
            self.tree.insert("", "end", iid=str(row["id"]),
                             values=(row["full_name"], row["group_name"]))
        if keep is not None and self.tree.exists(str(keep)):
            self.tree.selection_set(str(keep))
            self.tree.see(str(keep))

        filtered = bool(self.search_entry.get().strip()) or self._filter_group_id() is not None
        if filtered and total:
            self.subtitle_label.configure(text=f"Показано {len(rows)} из {total}")
        else:
            self.subtitle_label.configure(text=f"{total} {plural(total, STUDENT_FORMS)}")

        self._show_empty(None if rows else self._empty_text(total, filtered))
        self._update_buttons()

    def _empty_text(self, total: int, filtered: bool) -> str:
        if total == 0 and not self._groups:
            return "Студентов пока нет.\nСначала создайте группу в разделе «Группы»."
        if total == 0:
            return "Студентов пока нет.\nНажмите «Добавить студента», чтобы начать."
        return "Никого не найдено.\nИзмените запрос или выберите другую группу."

    def _show_empty(self, text: str | None) -> None:
        if text is None:
            self.empty_label.grid_remove()
            self.tree.grid()
            self.scrollbar.grid()
        else:
            self.tree.grid_remove()
            self.scrollbar.grid_remove()
            self.empty_label.configure(text=text)
            self.empty_label.grid(row=0, column=0, columnspan=2)

    def _update_buttons(self) -> None:
        state = "normal" if self._selected_id() is not None else "disabled"
        self.edit_btn.configure(state=state)
        self.delete_btn.configure(state=state)

    def _on_search(self, *_args) -> None:
        """Поиск с небольшой задержкой, чтобы не перерисовывать список на каждую букву."""
        if self._search_job is not None:
            self.after_cancel(self._search_job)
        self._search_job = self.after(200, self._load)

    # ---------------------------------------------------------- действия
    def _add(self) -> None:
        groups = self.db.get_groups()
        if not groups:
            show_info(self, "Нет групп",
                      "Сначала создайте хотя бы одну учебную группу в разделе «Группы».")
            return
        FormDialog(
            self, "Новый студент",
            submit=lambda name, gid: self.db.add_student(name, gid),
            name_label="ФИО студента", groups=groups,
            group_id=self._filter_group_id(), confirm_text="Добавить", keep_open=True,
        ).show()
        self.refresh()

    def _edit(self) -> None:
        student_id = self._selected_id()
        if student_id is None:
            return
        student = next((s for s in self.db.get_students() if s["id"] == student_id), None)
        if student is None:
            self.refresh()
            return
        FormDialog(
            self, "Редактирование студента",
            submit=lambda name, gid: self.db.update_student(student_id, name, gid),
            name_label="ФИО студента", name_value=student["full_name"],
            groups=self.db.get_groups(), group_id=student["group_id"],
        ).show()
        self.refresh()

    def _delete(self) -> None:
        student_id = self._selected_id()
        if student_id is None:
            return
        name = self.tree.item(str(student_id), "values")[0]
        if not ask_confirm(
                self, "Удаление студента",
                f"Удалить студента «{name}»? Вместе с ним будет удалена вся история его баллов."):
            return
        try:
            self.db.delete_student(student_id)
        except DatabaseError as exc:
            show_info(self, "Не удалось удалить", str(exc))
        self.refresh()

    def _on_double_click(self, event) -> None:
        if self.tree.identify_row(event.y):
            self._edit()
