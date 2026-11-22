"""Таймер — крупные цифры и минимум элементов.

Остаток считается по системным монотонным часам, а after() только
обновляет экран, поэтому таймер не зависает и не «уплывает», даже когда
открыт другой раздел программы.
"""
from __future__ import annotations

import math
import time

import customtkinter as ctk

import theme
from dialogs import InfoDialog
from theme import BasePage, flat, make_button, make_entry, restyle_button

IDLE, RUNNING, PAUSED, FINISHED = "idle", "running", "paused", "finished"
TICK_MS = 100
FLASH_TIMES = 8
MAX_MINUTES = 999


class TimerInputError(Exception):
    """Некорректный ввод времени (текст показывается пользователю)."""


class TimerPage(BasePage):
    def __init__(self, master, db, app) -> None:
        super().__init__(master, db, app, "Таймер", "Отсчёт времени на занятии")
        self._state = IDLE
        self._total = 0           # заданная длительность, секунд
        self._remaining = 0.0     # остаток на паузе, секунд
        self._end = 0.0           # момент окончания по time.monotonic()
        self._tick_job = None
        self._flash_job = None
        self._flash_left = 0

        self.body.grid_columnconfigure(0, weight=1)
        self.body.grid_rowconfigure(0, weight=1)
        center = flat(self.body)
        center.grid(row=0, column=0)

        # --- ввод времени (виден только до запуска)
        self.inputs = flat(center)
        self.inputs.pack()
        self.min_entry = self._time_entry(self.inputs, "5", "минуты", 0)
        ctk.CTkLabel(self.inputs, text=":", font=theme.font(28, "bold"),
                     text_color=theme.MUTED).grid(row=0, column=1, padx=10, pady=(0, 22))
        self.sec_entry = self._time_entry(self.inputs, "00", "секунды", 2)
        self.error_label = ctk.CTkLabel(center, text="", font=theme.font(13),
                                        text_color=theme.DANGER, height=20)
        self.error_label.pack(pady=(4, 0))

        # --- цифры
        self.time_label = ctk.CTkLabel(center, text="05:00", font=theme.font(168, "bold"),
                                       text_color=theme.TEXT)
        self.time_label.pack(pady=(0, 0))
        self.bar = ctk.CTkProgressBar(center, width=520, height=6, corner_radius=3,
                                      fg_color=theme.TRACK, progress_color=theme.ACCENT)
        self.bar.set(1)
        self.bar.pack(pady=(4, 0))
        self.status_label = ctk.CTkLabel(center, text="", font=theme.font(15),
                                         text_color=theme.MUTED)
        self.status_label.pack(pady=(14, 0))

        # --- управление
        controls = flat(center)
        controls.pack(pady=(26, 0))
        self.main_btn = make_button(controls, "Запуск", self._on_main, icon="play",
                                    width=190, height=56)
        self.main_btn.configure(font=theme.font(16, "bold"))
        self.main_btn.pack(side="left")
        self.reset_btn = make_button(controls, "Сброс", self.reset, kind="secondary",
                                     icon="reset", width=140, height=56,
                                     state="disabled", text_color_disabled=theme.DISABLED)
        self.reset_btn.configure(font=theme.font(15, "bold"))
        self.reset_btn.pack(side="left", padx=(12, 0))

        self._apply_state()

    def _time_entry(self, parent, default: str, caption: str, column: int):
        entry = make_entry(parent, width=96, height=52, justify="center")
        entry.configure(font=theme.font(24, "bold"))
        entry.insert(0, default)
        entry.grid(row=0, column=column)
        ctk.CTkLabel(parent, text=caption, font=theme.font(12), text_color=theme.MUTED
                     ).grid(row=1, column=column, pady=(4, 0))
        entry.bind("<KeyRelease>", lambda _e: self._preview())
        entry.bind("<Return>", lambda _e: self._on_main())
        return entry

    # ------------------------------------------------------------- ввод
    def _parse_input(self) -> int:
        def number(text: str) -> int:
            text = text.strip()
            if not text:
                return 0
            if not text.isdecimal():
                raise TimerInputError("Введите минуты и секунды целыми числами.")
            return int(text)

        minutes = number(self.min_entry.get())
        seconds = number(self.sec_entry.get())
        if seconds > 59:
            raise TimerInputError("Секунды: от 0 до 59.")
        if minutes > MAX_MINUTES:
            raise TimerInputError(f"Минуты: не больше {MAX_MINUTES}.")
        total = minutes * 60 + seconds
        if total <= 0:
            raise TimerInputError("Задайте время больше нуля.")
        return total

    def _preview(self) -> None:
        """Пока таймер не запущен, цифры показывают введённое время."""
        if self._state not in (IDLE, FINISHED):
            return
        if self._state == FINISHED:
            self.reset()
        try:
            self._show_time(self._parse_input())
            self.error_label.configure(text="")
        except TimerInputError:
            pass

    # ------------------------------------------------------------ вывод
    def _show_time(self, seconds: int) -> None:
        minutes, secs = divmod(max(seconds, 0), 60)
        self.time_label.configure(text=f"{minutes:02d}:{secs:02d}",
                                  font=theme.font(168 if minutes < 100 else 128, "bold"))

    def _apply_state(self) -> None:
        state = self._state
        if state == IDLE:
            restyle_button(self.main_btn, "primary", "Запуск", "play")
        elif state == RUNNING:
            restyle_button(self.main_btn, "secondary", "Пауза", "pause")
        elif state == PAUSED:
            restyle_button(self.main_btn, "primary", "Продолжить", "play")
        else:
            restyle_button(self.main_btn, "primary", "Запустить снова", "play")
        self.reset_btn.configure(state="disabled" if state == IDLE else "normal")

        status, color = {
            IDLE: ("Готов к запуску", theme.MUTED),
            RUNNING: ("Идёт отсчёт", theme.ACCENT),
            PAUSED: ("Пауза", theme.WARM),
            FINISHED: ("Время вышло!", theme.WARM),
        }[state]
        self.status_label.configure(text=status, text_color=color)

        # поля ввода нужны только до запуска
        if state in (IDLE, FINISHED):
            self.inputs.pack(before=self.error_label)
        else:
            self.inputs.pack_forget()
            self.error_label.configure(text="")
        if state != FINISHED:
            self.time_label.configure(text_color=theme.TEXT)
        self.bar.configure(progress_color=theme.WARM if state == PAUSED else theme.ACCENT)

    # ----------------------------------------------------------- действия
    def _on_main(self) -> None:
        if self._state == IDLE:
            self._start()
        elif self._state == RUNNING:
            self.pause()
        elif self._state == PAUSED:
            self.resume()
        else:
            self._start()           # «Запустить снова» — с тем же вводом

    def _start(self) -> None:
        try:
            total = self._parse_input()
        except TimerInputError as exc:
            self.error_label.configure(text=str(exc))
            return
        self.error_label.configure(text="")
        self._stop_flash()
        self._total = total
        self._remaining = float(total)
        self._run()

    def _run(self) -> None:
        self._end = time.monotonic() + self._remaining
        self._state = RUNNING
        self._apply_state()
        self._tick()

    def pause(self) -> None:
        if self._state != RUNNING:
            return
        self._cancel_tick()
        self._remaining = max(self._end - time.monotonic(), 0.0)
        self._state = PAUSED
        self._show_time(math.ceil(self._remaining))
        self._apply_state()

    def resume(self) -> None:
        if self._state == PAUSED:
            self._run()

    def reset(self) -> None:
        self._cancel_tick()
        self._stop_flash()
        self._state = IDLE
        self._apply_state()
        self.bar.set(1)
        try:
            self._show_time(self._parse_input())
        except TimerInputError:
            self._show_time(0)

    # --------------------------------------------------------- отсчёт
    def _tick(self) -> None:
        remaining = self._end - time.monotonic()
        if remaining <= 0:
            self._finish()
            return
        self._show_time(math.ceil(remaining))
        self.bar.set(remaining / self._total if self._total else 0)
        delay = max(10, min(TICK_MS, int(remaining * 1000) + 5))   # финиш — точно в срок
        self._tick_job = self.after(delay, self._tick)

    def _cancel_tick(self) -> None:
        if self._tick_job is not None:
            self.after_cancel(self._tick_job)
            self._tick_job = None

    def _finish(self) -> None:
        self._tick_job = None
        self._state = FINISHED
        self._remaining = 0.0
        self._show_time(0)
        self.bar.set(0)
        self._apply_state()
        self._flash_left = FLASH_TIMES
        self._flash()
        self._notify()

    def _notify(self) -> None:
        """Звук и окно «Время вышло» поверх любого раздела."""
        root = self.winfo_toplevel()
        try:
            root.deiconify()
            root.lift()
            self.bell()
        except Exception:           # уведомление не должно ломать программу
            pass
        InfoDialog(self, "Время вышло", "Заданное время истекло.")

    def _flash(self) -> None:
        """Цифры несколько раз мигают и остаются оранжевыми."""
        if self._flash_left <= 0:
            self._flash_job = None
            self.time_label.configure(text_color=theme.WARM)
            return
        self.time_label.configure(
            text_color=theme.WARM if self._flash_left % 2 == 0 else theme.TEXT)
        self._flash_left -= 1
        self._flash_job = self.after(350, self._flash)

    def _stop_flash(self) -> None:
        if self._flash_job is not None:
            self.after_cancel(self._flash_job)
            self._flash_job = None
        self.time_label.configure(text_color=theme.TEXT)
