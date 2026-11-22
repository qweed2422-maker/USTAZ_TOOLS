"""USTAZ TOOLS — модальные окна: форма, подтверждение, сообщение."""
from __future__ import annotations

import tkinter as tk
from typing import Callable

import customtkinter as ctk

import theme
from database import DatabaseError
from theme import make_button, make_entry, make_option

_WIDTH = 364  # ширина содержимого диалога


class _Modal(ctk.CTkToplevel):
    """Основа диалога: поверх главного окна, по центру, блокирует остальное."""

    def __init__(self, parent, title: str) -> None:
        root = parent.winfo_toplevel()
        super().__init__(root)
        self.title(title)
        self.configure(fg_color=theme.SURFACE)
        self.resizable(False, False)
        self.transient(root)
        self.result = None
        self._tries = 0
        self._prev_grab = None
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self.bind("<Escape>", lambda _e: self._cancel())

    def _finish(self) -> None:
        """Вызывается в конце конструктора: центрирует окно и забирает фокус."""
        self.update_idletasks()
        root = self.master
        x = root.winfo_rootx() + (root.winfo_width() - self.winfo_reqwidth()) // 2
        y = root.winfo_rooty() + (root.winfo_height() - self.winfo_reqheight()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.after(120, self._activate)

    def _activate(self) -> None:
        if not self.winfo_exists():
            return
        try:
            self.lift()
            self.focus_force()
            previous = self.grab_current()   # окно, которое было модальным до нас
            self.grab_set()
            if previous is not None and previous is not self:
                self._prev_grab = previous
        except tk.TclError:                 # окно ещё не показано — повторим
            self._tries += 1
            if self._tries < 10:
                self.after(60, self._activate)
            return
        self._on_ready()

    def _on_ready(self) -> None:
        pass

    def _cancel(self) -> None:
        self.result = None
        self.destroy()

    def destroy(self) -> None:
        previous, self._prev_grab = self._prev_grab, None
        super().destroy()
        if previous is not None:             # вернуть модальность прежнему окну
            try:
                if previous.winfo_exists():
                    previous.grab_set()
            except tk.TclError:
                pass

    def show(self):
        """Показывает диалог и ждёт закрытия. Возвращает результат."""
        self.wait_window(self)
        return self.result


class FormDialog(_Modal):
    """Форма: ФИО/название и (необязательно) выбор группы.

    submit(name, group_id) вызывается при сохранении. Если он бросает
    DatabaseError, текст ошибки показывается в диалоге, и окно остаётся открытым.
    keep_open=True — после успешного добавления форма очищается (удобно, когда
    нужно ввести сразу несколько студентов).
    """

    def __init__(self, parent, title: str, submit: Callable[[str, int | None], None],
                 name_label: str, name_value: str = "", groups: list[dict] | None = None,
                 group_id: int | None = None, confirm_text: str = "Сохранить",
                 keep_open: bool = False) -> None:
        super().__init__(parent, title)
        self._submit_cb = submit
        self._keep_open = keep_open
        self._groups = {g["name"]: g["id"] for g in (groups or [])}

        ctk.CTkLabel(self, text=title, font=theme.font(20, "bold"),
                     text_color=theme.TEXT, anchor="w"
                     ).pack(anchor="w", padx=28, pady=(26, 18))

        ctk.CTkLabel(self, text=name_label, font=theme.font(13),
                     text_color=theme.MUTED, anchor="w").pack(anchor="w", padx=28)
        self.name_entry = make_entry(self, width=_WIDTH)
        self.name_entry.pack(padx=28, pady=(6, 0))
        if name_value:
            self.name_entry.insert(0, name_value)

        self.group_menu = None
        if self._groups:
            ctk.CTkLabel(self, text="Группа", font=theme.font(13),
                         text_color=theme.MUTED, anchor="w"
                         ).pack(anchor="w", padx=28, pady=(14, 0))
            self.group_menu = make_option(self, list(self._groups), width=_WIDTH)
            self.group_menu.pack(padx=28, pady=(6, 0))
            selected = next((n for n, i in self._groups.items() if i == group_id),
                            next(iter(self._groups)))
            self.group_menu.set(selected)

        self.message = ctk.CTkLabel(self, text="", font=theme.font(13), anchor="w",
                                    justify="left", wraplength=_WIDTH,
                                    text_color=theme.DANGER)
        self.message.pack(fill="x", padx=28, pady=(10, 0))

        buttons = theme.flat(self)
        buttons.pack(fill="x", padx=28, pady=(12, 24))
        make_button(buttons, confirm_text, self._submit, width=130).pack(side="right")
        make_button(buttons, "Готово" if keep_open else "Отмена", self._cancel,
                    kind="secondary", width=110).pack(side="right", padx=(0, 10))

        self.bind("<Return>", lambda _e: self._submit())
        self._finish()

    def _on_ready(self) -> None:
        self.name_entry.focus_set()
        self.name_entry.select_range(0, "end")

    def _set_message(self, text: str, error: bool) -> None:
        self.message.configure(text=text,
                               text_color=theme.DANGER if error else theme.ACCENT)

    def _submit(self) -> None:
        name = self.name_entry.get()
        group_id = self._groups.get(self.group_menu.get()) if self.group_menu else None
        try:
            self._submit_cb(name, group_id)
        except DatabaseError as exc:
            self._set_message(str(exc), error=True)
            return
        if self._keep_open:
            added = " ".join(name.split())
            self.name_entry.delete(0, "end")
            self._set_message(f"Добавлен: {added}", error=False)
            self.name_entry.focus_set()
        else:
            self.destroy()


class ConfirmDialog(_Modal):
    def __init__(self, parent, title: str, message: str,
                 confirm_text: str = "Удалить", danger: bool = True) -> None:
        super().__init__(parent, title)
        self.result = False
        ctk.CTkLabel(self, text=title, font=theme.font(20, "bold"),
                     text_color=theme.TEXT, anchor="w"
                     ).pack(anchor="w", padx=28, pady=(26, 10))
        ctk.CTkLabel(self, text=message, font=theme.font(14), text_color=theme.MUTED,
                     anchor="w", justify="left", wraplength=_WIDTH,
                     width=_WIDTH).pack(anchor="w", padx=28)
        buttons = theme.flat(self)
        buttons.pack(fill="x", padx=28, pady=(22, 24))
        make_button(buttons, confirm_text, self._confirm,
                    kind="danger" if danger else "primary", width=130).pack(side="right")
        make_button(buttons, "Отмена", self._cancel, kind="secondary",
                    width=110).pack(side="right", padx=(0, 10))
        self.bind("<Return>", lambda _e: self._confirm())
        self._finish()

    def _confirm(self) -> None:
        self.result = True
        self.destroy()

    def _cancel(self) -> None:
        self.result = False
        self.destroy()


class InfoDialog(_Modal):
    def __init__(self, parent, title: str, message: str) -> None:
        super().__init__(parent, title)
        ctk.CTkLabel(self, text=title, font=theme.font(20, "bold"),
                     text_color=theme.TEXT, anchor="w"
                     ).pack(anchor="w", padx=28, pady=(26, 10))
        ctk.CTkLabel(self, text=message, font=theme.font(14), text_color=theme.MUTED,
                     anchor="w", justify="left", wraplength=_WIDTH,
                     width=_WIDTH).pack(anchor="w", padx=28)
        buttons = theme.flat(self)
        buttons.pack(fill="x", padx=28, pady=(22, 24))
        make_button(buttons, "Понятно", self._cancel, width=130).pack(side="right")
        self.bind("<Return>", lambda _e: self._cancel())
        self._finish()


def ask_confirm(parent, title: str, message: str, confirm_text: str = "Удалить",
                danger: bool = True) -> bool:
    return bool(ConfirmDialog(parent, title, message, confirm_text, danger).show())


def show_info(parent, title: str, message: str) -> None:
    InfoDialog(parent, title, message).show()
