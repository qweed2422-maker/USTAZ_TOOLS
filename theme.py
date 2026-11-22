"""USTAZ TOOLS — палитра, типографика и общие элементы интерфейса."""
from __future__ import annotations

import datetime as dt
import json
import os
from tkinter import ttk

import customtkinter as ctk

import icons
from database import DB_PATH

# --- Темы -------------------------------------------------------------------
# Единственный источник цветов. Каждая константа ниже — пара (светлый, тёмный):
# CustomTkinter сам подставляет нужный цвет и обновляет виджеты при смене темы.
PALETTES = {
    "light": {
        "BG": "#F3F5F2",            # фон приложения
        "SIDEBAR": "#E9EEEA",       # боковая панель
        "SURFACE": "#FFFFFF",       # рабочие поверхности, карточки
        "SURFACE2": "#E9EFEB",      # второстепенные поверхности
        "SURFACE2_HOVER": "#DDE7E0",
        "LINE": "#DCE5DE",          # границы и разделители
        "ACCENT": "#438D75",        # основной акцент
        "ACCENT_HOVER": "#36765F",
        "WARM": "#C58B52",          # дополнительный тёплый акцент
        "WARM_HOVER": "#B07A45",
        "DANGER": "#C96560",        # только для удаления
        "DANGER_HOVER": "#B5544F",
        "TEXT": "#263B32",
        "MUTED": "#718078",
        "SELECT": "#DDEDE4",        # выделенная строка таблицы
        # производные
        "ACCENT_TEXT": "#F7FBF8",   # текст на акцентной кнопке
        "WARM_TEXT": "#2B1B0A",
        "DANGER_TEXT": "#FFF8F7",
        "DANGER_SOFT": "#F5E3E1",   # фон кнопки удаления при наведении
        "DISABLED": "#A5B2AA",      # текст отключённых элементов
        "TRACK": "#D9E3DC",         # дорожка прогресса и переключателя
        "SCROLL": "#C5D3CA",        # полосы прокрутки
        "SCROLL_HOVER": "#AFC0B5",
        "KNOB": "#FFFFFF",          # ползунок переключателя
        "KNOB_HOVER": "#EEF3EF",
        "OPTION_HOVER": "#CFDCD4",  # кнопка выпадающего списка при наведении
    },
    "dark": {
        "BG": "#171D1B",
        "SIDEBAR": "#1D2622",
        "SURFACE": "#242F2A",
        "SURFACE2": "#2D3933",
        "SURFACE2_HOVER": "#39483F",
        "LINE": "#35433B",
        "ACCENT": "#72B99A",
        "ACCENT_HOVER": "#5EA685",
        "WARM": "#E1AC75",
        "WARM_HOVER": "#CD9A62",
        "DANGER": "#DC7972",
        "DANGER_HOVER": "#C8665F",
        "TEXT": "#E6EEE8",
        "MUTED": "#9AA99F",
        "SELECT": "#30483B",
        "ACCENT_TEXT": "#10221B",
        "WARM_TEXT": "#2A1A08",
        "DANGER_TEXT": "#2A0F0D",
        "DANGER_SOFT": "#3C2E2D",
        "DISABLED": "#66756D",
        "TRACK": "#34423A",
        "SCROLL": "#3A4A41",
        "SCROLL_HOVER": "#4B5F53",
        "KNOB": "#E6EEE8",
        "KNOB_HOVER": "#BFCBC4",
        "OPTION_HOVER": "#46594E",
    },
}
THEMES = ("light", "dark")
DEFAULT_THEME = "dark"


def _pair(name: str) -> tuple[str, str]:
    return PALETTES["light"][name], PALETTES["dark"][name]


BG = _pair("BG")
SIDEBAR = _pair("SIDEBAR")
SURFACE = _pair("SURFACE")
SURFACE2 = _pair("SURFACE2")
SURFACE2_HOVER = _pair("SURFACE2_HOVER")
LINE = _pair("LINE")
ACCENT = _pair("ACCENT")
ACCENT_HOVER = _pair("ACCENT_HOVER")
WARM = _pair("WARM")
WARM_HOVER = _pair("WARM_HOVER")
DANGER = _pair("DANGER")
DANGER_HOVER = _pair("DANGER_HOVER")
TEXT = _pair("TEXT")
MUTED = _pair("MUTED")
SELECT = _pair("SELECT")
ACCENT_TEXT = _pair("ACCENT_TEXT")
WARM_TEXT = _pair("WARM_TEXT")
DANGER_TEXT = _pair("DANGER_TEXT")
DANGER_SOFT = _pair("DANGER_SOFT")
DISABLED = _pair("DISABLED")
TRACK = _pair("TRACK")
SCROLL = _pair("SCROLL")
SCROLL_HOVER = _pair("SCROLL_HOVER")
KNOB = _pair("KNOB")
KNOB_HOVER = _pair("KNOB_HOVER")
OPTION_HOVER = _pair("OPTION_HOVER")

FONT_FAMILY = "Segoe UI"

# вид кнопки: (фон, фон при наведении, цвет текста и иконки)
_BUTTON_STYLES = {
    "primary": (ACCENT, ACCENT_HOVER, ACCENT_TEXT),
    "warm": (WARM, WARM_HOVER, WARM_TEXT),
    "secondary": (SURFACE2, SURFACE2_HOVER, TEXT),
    "ghost": ("transparent", SURFACE2, MUTED),
    "danger": (DANGER, DANGER_HOVER, DANGER_TEXT),
}


def current_mode() -> str:
    """'light' или 'dark' — активная сейчас тема."""
    return "light" if ctk.get_appearance_mode().lower() == "light" else "dark"


def resolve(color):
    """Пара (светлый, тёмный) -> строка для текущей темы.

    Нужна только там, где цвет получает не CustomTkinter, а «чистый» tkinter/ttk
    (стили таблиц, теги строк, рисование иконок).
    """
    if isinstance(color, (tuple, list)):
        return color[0] if current_mode() == "light" else color[1]
    return color


# --- Сохранение выбранной темы (settings.json рядом с программой)
SETTINGS_PATH = DB_PATH.parent / "settings.json"


def load_theme_mode() -> str:
    """Последняя выбранная тема; при отсутствии или порче файла — тёмная."""
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return DEFAULT_THEME
    mode = data.get("theme") if isinstance(data, dict) else None
    return mode if mode in THEMES else DEFAULT_THEME


def save_theme_mode(mode: str) -> None:
    """Записывает тему в settings.json. Ошибка записи не должна ломать программу."""
    if mode not in THEMES:
        return
    try:
        try:
            with open(SETTINGS_PATH, encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict):
                data = {}
        except (OSError, ValueError):
            data = {}
        data["theme"] = mode
        tmp = SETTINGS_PATH.with_name(SETTINGS_PATH.name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, SETTINGS_PATH)
    except OSError:
        pass


def font(size: int = 14, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


def make_button(master, text, command=None, kind="primary", width=140,
                height=40, icon=None, **kwargs) -> ctk.CTkButton:
    """Единый стиль кнопок: primary, warm, secondary, ghost, danger."""
    fg, hover, text_color = _BUTTON_STYLES[kind]
    kwargs.setdefault("text_color_disabled", DISABLED)
    if icon:
        kwargs["image"] = icons.get(icon, text_color, 18)
        kwargs["compound"] = "left"
    return ctk.CTkButton(
        master, text=text, command=command, width=width, height=height,
        corner_radius=10, fg_color=fg, hover_color=hover, text_color=text_color,
        font=font(14, "bold"), **kwargs,
    )


def restyle_button(button: ctk.CTkButton, kind: str, text: str | None = None,
                   icon: str | None = None) -> None:
    """Меняет вид уже созданной кнопки (например, «Пауза» <-> «Продолжить»)."""
    fg, hover, text_color = _BUTTON_STYLES[kind]
    options = {"fg_color": fg, "hover_color": hover, "text_color": text_color}
    if text is not None:
        options["text"] = text
    if icon:
        options["image"] = icons.get(icon, text_color, 18)
    button.configure(**options)


def flat(master, **kwargs) -> ctk.CTkFrame:
    """Прозрачный контейнер без лишних размеров по умолчанию (у CTkFrame это 200x200)."""
    kwargs.setdefault("fg_color", "transparent")
    kwargs.setdefault("width", 1)
    kwargs.setdefault("height", 1)
    return ctk.CTkFrame(master, **kwargs)


def make_entry(master, placeholder: str = "", width: int = 240, height: int = 40,
               **kwargs) -> ctk.CTkEntry:
    return ctk.CTkEntry(
        master, placeholder_text=placeholder, width=width, height=height,
        corner_radius=10, fg_color=SURFACE2, border_width=1, border_color=LINE,
        text_color=TEXT, placeholder_text_color=MUTED, font=font(14), **kwargs,
    )


def make_option(master, values, command=None, width: int = 200, height: int = 40,
                **kwargs) -> ctk.CTkOptionMenu:
    return ctk.CTkOptionMenu(
        master, values=list(values) or [""], command=command, width=width,
        height=height, corner_radius=10, fg_color=SURFACE2,
        button_color=SURFACE2_HOVER, button_hover_color=OPTION_HOVER,
        text_color=TEXT, dropdown_fg_color=SURFACE2,
        dropdown_hover_color=SURFACE2_HOVER, dropdown_text_color=TEXT,
        font=font(14), dropdown_font=font(14), anchor="w",
        dynamic_resizing=False, **kwargs,
    )


def make_icon_button(master, icon: str, command=None, size: int = 34,
                     color: str = MUTED, hover: str = SURFACE2,
                     **kwargs) -> ctk.CTkButton:
    """Квадратная кнопка только с иконкой."""
    kwargs.setdefault("fg_color", "transparent")
    return ctk.CTkButton(
        master, text="", image=icons.get(icon, color, 18), command=command,
        width=size, height=size, corner_radius=8, hover_color=hover, **kwargs,
    )


def plural(n: int, forms: tuple[str, str, str]) -> str:
    """Склонение: plural(2, ('студент', 'студента', 'студентов')) -> 'студента'."""
    n10, n100 = abs(n) % 10, abs(n) % 100
    if n10 == 1 and n100 != 11:
        return forms[0]
    if 2 <= n10 <= 4 and not 12 <= n100 <= 14:
        return forms[1]
    return forms[2]


def apply_tree_style(widget) -> None:
    """Стиль ttk.Treeview ('Ustaz.Treeview') в цветах текущей темы.

    ttk не понимает пары цветов, поэтому вызывается заново при каждой смене темы.
    """
    style = ttk.Style(widget)
    style.theme_use("clam")
    surface, text, muted, select = (resolve(c) for c in (SURFACE, TEXT, MUTED, SELECT))
    scale = widget.winfo_fpixels("1i") / 96
    style.configure("Ustaz.Treeview", background=surface, fieldbackground=surface,
                    foreground=text, borderwidth=0, relief="flat",
                    rowheight=round(40 * scale), font=(FONT_FAMILY, 11))
    style.configure("Ustaz.Treeview.Heading", background=surface, foreground=muted,
                    relief="flat", borderwidth=0, padding=(8, 10),
                    font=(FONT_FAMILY, 10, "bold"))
    style.map("Ustaz.Treeview", background=[("selected", select)],
              foreground=[("selected", text)])
    style.map("Ustaz.Treeview.Heading", background=[("active", surface)])
    style.layout("Ustaz.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])


def format_timestamp(value: str) -> str:
    """'2026-11-20 14:05:33' -> 'Сегодня, 14:05' / 'Вчера, 14:05' / '20.11.2026, 14:05'."""
    try:
        moment = dt.datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return str(value)
    today = dt.date.today()
    if moment.date() == today:
        return f"Сегодня, {moment:%H:%M}"
    if moment.date() == today - dt.timedelta(days=1):
        return f"Вчера, {moment:%H:%M}"
    return f"{moment:%d.%m.%Y, %H:%M}"


class BasePage(ctk.CTkFrame):
    """Основа всех страниц: заголовок и подзаголовок сверху, рабочая область self.body.

    refresh() вызывается при каждом открытии страницы — страница перечитывает
    данные из базы. Композиция body у каждой страницы своя.
    """

    def __init__(self, master, db, app, title: str, subtitle: str = "") -> None:
        super().__init__(master, fg_color=BG, corner_radius=0)
        self.db = db
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=40, pady=(34, 0))
        self.title_label = ctk.CTkLabel(header, text=title, font=font(30, "bold"),
                                        text_color=TEXT, anchor="w")
        self.title_label.pack(anchor="w")
        self.subtitle_label = ctk.CTkLabel(header, text=subtitle, font=font(14),
                                           text_color=MUTED, anchor="w")
        self.subtitle_label.pack(anchor="w", pady=(2, 0))

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=1, column=0, sticky="nsew", padx=40, pady=(26, 32))

    def refresh(self) -> None:
        """Обновить данные страницы. Переопределяется в наследниках."""

    def apply_theme(self) -> None:
        """Вызывается при смене темы. Страницы с «чистыми» tk-виджетами переопределяют."""

    def destroy(self) -> None:
        """При закрытии программы отменяем отложенные after()-задачи страницы."""
        for name in ("_tick_job", "_flash_job", "_job", "_delta_job", "_search_job"):
            job = getattr(self, name, None)
            if job is not None:
                try:
                    self.after_cancel(job)
                except Exception:
                    pass
        super().destroy()
