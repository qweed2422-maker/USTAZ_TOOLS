"""Randomizer — случайный выбор студента. Имя на «сцене» — главный элемент."""
from __future__ import annotations

import random

import customtkinter as ctk

import icons
import theme
from theme import BasePage, flat, make_button, make_option, plural

ALL_STUDENTS = "Все студенты"
STUDENT_FORMS = ("студент", "студента", "студентов")
ANIMATION_STEPS = 14


class RandomizerPage(BasePage):
    def __init__(self, master, db, app) -> None:
        super().__init__(master, db, app, "Randomizer")
        self._groups: dict[str, int] = {}
        self._drawn: set[int] = set()       # кто уже выпадал в текущем круге
        self._current: dict | None = None   # последний выбранный студент
        self._busy = False                  # идёт анимация выбора
        self._pending: dict | None = None   # студент, которого «выбирает» анимация
        self._job = None

        self.body.grid_columnconfigure(0, weight=1)
        self.body.grid_rowconfigure(1, weight=1)

        # --- верхняя панель: источник и режим
        controls = flat(self.body)
        controls.grid(row=0, column=0, sticky="ew")
        controls.grid_columnconfigure(1, weight=1)
        self.group_menu = make_option(controls, [ALL_STUDENTS], width=240,
                                      command=lambda _v: self._on_source_change())
        self.group_menu.grid(row=0, column=0)
        self.no_repeat = ctk.CTkSwitch(
            controls, text="Без повторений", command=self._on_mode_change,
            font=theme.font(14, "bold"), text_color=theme.TEXT,
            progress_color=theme.ACCENT, fg_color=theme.TRACK,
            button_color=theme.KNOB, button_hover_color=theme.KNOB_HOVER)
        self.no_repeat.grid(row=0, column=2)

        # --- сцена
        stage = ctk.CTkFrame(self.body, fg_color=theme.SURFACE, border_width=1, border_color=theme.LINE,
                             corner_radius=20, height=1)
        stage.grid(row=1, column=0, sticky="nsew", pady=(16, 0))
        stage.grid_columnconfigure(0, weight=1)
        stage.grid_rowconfigure(0, weight=1)
        self.stage = stage

        inner = flat(stage)
        inner.grid(row=0, column=0)
        ctk.CTkLabel(inner, text="", image=icons.get("dice", theme.ACCENT, 28),
                     width=64, height=64, corner_radius=32, fg_color=theme.SURFACE2
                     ).pack()
        self.caption = ctk.CTkLabel(inner, text="СЛУЧАЙНЫЙ ВЫБОР", font=theme.font(12, "bold"),
                                    text_color=theme.MUTED)
        self.caption.pack(pady=(16, 8))
        self.name_label = ctk.CTkLabel(inner, text="", font=theme.font(28),
                                       text_color=theme.MUTED, justify="center",
                                       wraplength=700)
        self.name_label.pack()
        self.group_label = ctk.CTkLabel(inner, text="", font=theme.font(18),
                                        text_color=theme.ACCENT)
        self.group_label.pack(pady=(10, 0))

        # --- кнопки
        buttons = flat(self.body)
        buttons.grid(row=2, column=0, pady=(20, 0))
        self.pick_btn = make_button(buttons, "Выбрать студента", self._pick, icon="dice",
                                    width=270, height=56)
        self.pick_btn.configure(font=theme.font(16, "bold"))
        self.pick_btn.pack(side="left")
        self.repick_btn = make_button(buttons, "Повторный выбор", self._repick,
                                      kind="secondary", icon="reset", width=220, height=56,
                                      state="disabled", text_color_disabled=theme.DISABLED)
        self.repick_btn.configure(font=theme.font(15, "bold"))
        self.repick_btn.pack(side="left", padx=(14, 0))

        self._show_idle()

    # ------------------------------------------------------------ данные
    def refresh(self) -> None:
        groups = self.db.get_groups()
        self._groups = {g["name"]: g["id"] for g in groups}
        current = self.group_menu.get()
        self.group_menu.configure(values=[ALL_STUDENTS, *self._groups])
        self.group_menu.set(current if current in self._groups else ALL_STUDENTS)
        students = self._students()
        ids = {s["id"] for s in students}
        if self._busy and (self._pending is None or self._pending["id"] not in ids):
            self._cancel_animation()        # выбираемого студента уже нет в списке
        self._drawn &= ids
        if not self._busy:
            self._restore_view(students)
        self._update_info()
        self._update_buttons()

    def _restore_view(self, students: list[dict]) -> None:
        """Показывает актуальное состояние сцены по свежим данным из базы."""
        by_id = {s["id"]: s for s in students}
        if self._current is not None:
            self._current = by_id.get(self._current["id"])   # свежие данные или None
        if not students:
            self._show_empty()
        elif self._current is not None:
            self._show_name(self._current["full_name"], self._current["group_name"], final=True)
        else:
            self._show_idle()

    def _group_id(self) -> int | None:
        return self._groups.get(self.group_menu.get())

    def _students(self) -> list[dict]:
        return self.db.get_students(group_id=self._group_id())

    # ------------------------------------------------------------ вид
    def _show_idle(self) -> None:
        self.caption.configure(text="СЛУЧАЙНЫЙ ВЫБОР")
        self.name_label.configure(text="Нажмите «Выбрать студента»",
                                  font=theme.font(28), text_color=theme.MUTED)
        self.group_label.configure(text="")

    def _show_empty(self) -> None:
        self.caption.configure(text="СПИСОК ПУСТ")
        self.name_label.configure(
            text="Нет студентов для выбора.\nДобавьте их в разделе «Студенты».",
            font=theme.font(24), text_color=theme.MUTED)
        self.group_label.configure(text="")

    def _show_name(self, name: str, group: str, final: bool) -> None:
        size = 58 if len(name) <= 20 else 46 if len(name) <= 30 else 36
        self.name_label.configure(
            text=name, font=theme.font(size, "bold"),
            text_color=theme.TEXT if final else theme.MUTED,
            wraplength=max(self.stage.winfo_width() - 100, 320))
        self.group_label.configure(text=group if final else "")
        self.caption.configure(text="ВЫБРАН СТУДЕНТ" if final else "ВЫБИРАЕМ…")

    def _update_info(self) -> None:
        students = self._students()
        total = len(students)
        if not total:
            self.subtitle_label.configure(text="Список студентов пуст")
        elif self.no_repeat.get():
            left = total - len(self._drawn & {s["id"] for s in students})
            if left:
                self.subtitle_label.configure(text=f"Осталось в круге: {left} из {total}")
            else:
                self.subtitle_label.configure(
                    text="Круг завершён — следующий выбор начнёт новый")
        else:
            self.subtitle_label.configure(text=f"{total} {plural(total, STUDENT_FORMS)} в списке")

    def _update_buttons(self) -> None:
        self.pick_btn.configure(state="disabled" if self._busy else "normal")
        can_repeat = self._current is not None and not self._busy
        self.repick_btn.configure(state="normal" if can_repeat else "disabled")

    # ----------------------------------------------------------- события
    def _on_source_change(self) -> None:
        self._cancel_animation()
        self._drawn.clear()
        self._current = None
        students = self._students()
        self._show_idle() if students else self._show_empty()
        self._update_info()
        self._update_buttons()

    def _on_mode_change(self) -> None:
        self._drawn.clear()
        self._update_info()

    def _cancel_animation(self) -> None:
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        if self._pending is not None:        # прерванный выбор не должен «сжигать» студента
            self._drawn.discard(self._pending["id"])
            self._pending = None
        self._busy = False

    # ------------------------------------------------------------- выбор
    def _pick(self) -> None:
        self._run_draw(avoid_current=False)

    def _repick(self) -> None:
        """Выбрать другого студента вместо текущего."""
        self._run_draw(avoid_current=True)

    def _run_draw(self, avoid_current: bool) -> None:
        if self._busy:
            return
        students = self._students()
        if not students:
            self._current = None
            self._show_empty()
            self._update_info()
            self._update_buttons()
            return

        pool = students
        if self.no_repeat.get():
            self._drawn &= {s["id"] for s in students}
            pool = [s for s in students if s["id"] not in self._drawn]
            if not pool:                         # круг завершён — список обновляется
                self._drawn.clear()
                pool = students
                avoid_current = True             # не повторять только что выпавшего
        if avoid_current and self._current is not None:
            others = [s for s in pool if s["id"] != self._current["id"]]
            if others:
                pool = others

        choice = random.choice(pool)
        if self.no_repeat.get():
            self._drawn.add(choice["id"])

        self._busy = True
        self._pending = choice
        self._update_buttons()
        self._animate(0, choice, [s["full_name"] for s in students])

    def _animate(self, step: int, choice: dict, names: list[str]) -> None:
        """Короткая «перемотка» имён, затем итог. Не блокирует интерфейс."""
        if step < ANIMATION_STEPS:
            self._show_name(random.choice(names), "", final=False)
            self._job = self.after(35 + step * 12,
                                   lambda: self._animate(step + 1, choice, names))
            return
        self._job = None
        self._busy = False
        self._pending = None
        ids = {s["id"] for s in self._students()}
        if self._current is not None and self._current["id"] not in ids:
            self._current = None
        if choice["id"] not in ids:          # студента удалили, пока шла анимация
            self._drawn.discard(choice["id"])
            self._run_draw(avoid_current=False)
            return
        self._current = choice
        self._show_name(choice["full_name"], choice["group_name"], final=True)
        self._update_info()
        self._update_buttons()
