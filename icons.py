"""USTAZ TOOLS — линейные иконки, нарисованные программно (Pillow).

Внешние файлы не нужны: иконка рисуется в высоком разрешении, сглаживается
и перекрашивается в нужный цвет. Использование:

    icons.get("home", "#65B8A5", 20)   # -> CTkImage
"""
from __future__ import annotations

import math
from functools import lru_cache

import customtkinter as ctk
from PIL import Image, ImageDraw

_GRID = 24.0      # иконки проектируются на сетке 24x24
_SUPER = 8        # во сколько раз рисуем крупнее для сглаживания
_STROKE = 1.9     # толщина линии в единицах сетки
_HALF = _STROKE / 2


class _Pen:
    """Рисует маску иконки (белое на чёрном), цвет добавляется позже."""

    def __init__(self, px: int) -> None:
        self.k = px * _SUPER / _GRID
        self.mask = Image.new("L", (px * _SUPER, px * _SUPER), 0)
        self.d = ImageDraw.Draw(self.mask)
        self.w = max(1, round(_STROKE * self.k))

    def _pts(self, pts):
        return [(x * self.k, y * self.k) for x, y in pts]

    def dot(self, x, y, r) -> None:
        k = self.k
        self.d.ellipse([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], fill=255)

    def line(self, pts) -> None:
        self.d.line(self._pts(pts), fill=255, width=self.w, joint="curve")
        for x, y in pts:                      # скруглённые концы и углы
            self.dot(x, y, _HALF)

    def closed(self, pts) -> None:
        self.line(list(pts) + [pts[0]])

    def circle(self, cx, cy, r) -> None:
        k, r = self.k, r + _HALF               # обводка рисуется внутрь рамки
        self.d.ellipse([(cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k],
                       outline=255, width=self.w)

    def rrect(self, x0, y0, x1, y1, r, fill=False) -> None:
        k = self.k
        if fill:
            self.d.rounded_rectangle([x0 * k, y0 * k, x1 * k, y1 * k],
                                     radius=r * k, fill=255)
        else:
            h = _HALF
            self.d.rounded_rectangle([(x0 - h) * k, (y0 - h) * k, (x1 + h) * k, (y1 + h) * k],
                                     radius=(r + h) * k, outline=255, width=self.w)

    def arc(self, cx, cy, r, start, end) -> None:
        k, rr = self.k, r + _HALF
        self.d.arc([(cx - rr) * k, (cy - rr) * k, (cx + rr) * k, (cy + rr) * k],
                   start, end, fill=255, width=self.w)
        for a in (start, end):
            rad = math.radians(a)
            self.dot(cx + r * math.cos(rad), cy + r * math.sin(rad), _HALF)

    def polygon(self, pts) -> None:
        self.d.polygon(self._pts(pts), fill=255)
        self.closed(pts)


# ----------------------------------------------------------------- иконки
def _home(p):
    p.line([(3, 11), (12, 3), (21, 11)])
    p.line([(5.5, 9.5), (5.5, 20.5), (18.5, 20.5), (18.5, 9.5)])
    p.line([(10, 20.5), (10, 14.5), (14, 14.5), (14, 20.5)])


def _groups(p):
    for x, y in ((3.5, 3.5), (13.5, 3.5), (3.5, 13.5), (13.5, 13.5)):
        p.rrect(x, y, x + 7, y + 7, 2)


def _students(p):
    p.circle(12, 8, 4)
    p.arc(12, 21.5, 7.5, 180, 360)


def _dice(p):
    p.rrect(3.5, 3.5, 20.5, 20.5, 4.5)
    for x, y in ((8.5, 8.5), (15.5, 8.5), (12, 12), (8.5, 15.5), (15.5, 15.5)):
        p.dot(x, y, 1.35)


def _teams(p):
    nodes, r = [(12, 6), (5.5, 17.5), (18.5, 17.5)], 3
    for i in range(3):
        for j in range(i + 1, 3):
            (ax, ay), (bx, by) = nodes[i], nodes[j]
            dx, dy = bx - ax, by - ay
            n = math.hypot(dx, dy)
            ux, uy = dx / n, dy / n
            gap = r + 1.7
            p.line([(ax + ux * gap, ay + uy * gap), (bx - ux * gap, by - uy * gap)])
    for cx, cy in nodes:
        p.circle(cx, cy, r)


def _star(p):
    pts = []
    for i in range(10):
        ang = math.radians(-90 + i * 36)
        rad = 9.6 if i % 2 == 0 else 4.3
        pts.append((12 + rad * math.cos(ang), 12.9 + rad * math.sin(ang)))
    p.closed(pts)


def _timer(p):
    p.circle(12, 13.5, 8)
    p.line([(12, 13.5), (12, 9)])
    p.line([(12, 13.5), (15, 15.5)])
    p.line([(9.5, 2.5), (14.5, 2.5)])


def _chevron(p):
    p.line([(9, 6), (15, 12), (9, 18)])


def _plus(p):
    p.line([(12, 5), (12, 19)])
    p.line([(5, 12), (19, 12)])


def _minus(p):
    p.line([(5, 12), (19, 12)])


def _search(p):
    p.circle(10.5, 10.5, 6)
    p.line([(15, 15), (20, 20)])


def _edit(p):
    p.closed([(4, 20), (5, 15), (16, 4), (20, 8), (9, 19)])
    p.line([(14, 6), (18, 10)])


def _trash(p):
    p.line([(4, 7), (20, 7)])
    p.line([(6, 7), (7, 20), (17, 20), (18, 7)])
    p.line([(9, 7), (9, 4), (15, 4), (15, 7)])


def _play(p):
    p.polygon([(7.5, 4.5), (19, 12), (7.5, 19.5)])


def _pause(p):
    p.rrect(6, 4.5, 10, 19.5, 1.2, fill=True)
    p.rrect(14, 4.5, 18, 19.5, 1.2, fill=True)


def _reset(p):
    p.arc(12, 12, 7.5, 40, 340)
    p.line([(19.3, 3.8), (19.3, 8.8), (14.3, 8.8)])


def _check(p):
    p.line([(4.5, 12.5), (10, 18), (19.5, 6.5)])


def _sun(p):
    p.circle(12, 12, 4)
    for i in range(8):
        ang = math.radians(i * 45)
        c, s_ = math.cos(ang), math.sin(ang)
        p.line([(12 + 7.4 * c, 12 + 7.4 * s_), (12 + 9.6 * c, 12 + 9.6 * s_)])


def _moon(p):
    """Контурный полумесяц: внешняя окружность минус «откус» второй окружностью."""
    c0, r0 = (11.5, 12.5), 8.6          # большая окружность
    c1, r1 = (17.0, 8.0), 7.2           # окружность откуса
    dx, dy = c1[0] - c0[0], c1[1] - c0[1]
    d = math.hypot(dx, dy)
    a = (r0 ** 2 - r1 ** 2 + d ** 2) / (2 * d)
    beta = math.acos(a / r0)
    gamma = math.acos((d - a) / r1)
    phi = math.atan2(dy, dx)            # направление на центр откуса
    psi = math.atan2(-dy, -dx)          # направление с откуса на большую окружность

    def arc(c, r, a0, a1, n=28):
        return [(c[0] + r * math.cos(a0 + (a1 - a0) * i / n),
                 c[1] + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]

    outer = arc(c0, r0, phi + beta, phi + 2 * math.pi - beta)
    inner = arc(c1, r1, psi - gamma, psi + gamma)
    last = outer[-1]
    if math.dist(last, inner[0]) > math.dist(last, inner[-1]):
        inner.reverse()
    p.closed(outer + inner)


_ICONS = {
    "home": _home, "groups": _groups, "students": _students, "dice": _dice,
    "teams": _teams, "star": _star, "timer": _timer, "chevron": _chevron,
    "plus": _plus, "minus": _minus, "search": _search, "edit": _edit,
    "trash": _trash, "play": _play, "pause": _pause, "reset": _reset,
    "check": _check, "sun": _sun, "moon": _moon,
}


@lru_cache(maxsize=None)
def get(name: str, color, size: int = 20) -> ctk.CTkImage:
    """Иконка нужного цвета и размера (рисуется в 2x для чёткости на HiDPI).

    color — строка '#RRGGBB' или пара (светлый, тёмный): CTkImage сам
    переключает вариант при смене темы.
    """
    light, dark = color if isinstance(color, (tuple, list)) else (color, color)
    px = size * 2
    pen = _Pen(px)
    _ICONS[name](pen)
    mask = pen.mask.resize((px, px), Image.LANCZOS)

    def tinted(value: str) -> Image.Image:
        img = Image.new("RGBA", (px, px), value)
        img.putalpha(mask)
        return img

    return ctk.CTkImage(light_image=tinted(light), dark_image=tinted(dark),
                        size=(size, size))
