"""USTAZ TOOLS — слой работы с базой данных SQLite.

Все страницы обращаются к данным только через класс Database.
Файл базы ustaz_tools.db создаётся автоматически рядом с программой.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

# Файл базы лежит рядом с программой (при сборке в .exe — рядом с .exe)
_BASE_DIR = (Path(sys.executable).parent if getattr(sys, "frozen", False)
             else Path(__file__).resolve().parent)
DB_PATH = _BASE_DIR / "ustaz_tools.db"


class DatabaseError(Exception):
    """Ошибка с понятным для пользователя текстом."""


SCHEMA = """
CREATE TABLE IF NOT EXISTS "groups" (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS students (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name  TEXT NOT NULL,
    group_id   INTEGER NOT NULL REFERENCES "groups"(id) ON DELETE RESTRICT,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS scores (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    points     INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS idx_students_group ON students(group_id);
CREATE INDEX IF NOT EXISTS idx_scores_student ON scores(student_id);
"""


def _clean(text: str | None, label: str, max_len: int = 100) -> str:
    """Убирает лишние пробелы и проверяет, что значение не пустое."""
    value = " ".join((text or "").split())
    if not value:
        raise DatabaseError(f"{label} не может быть пустым.")
    if len(value) > max_len:
        raise DatabaseError(f"{label} слишком длинное (максимум {max_len} символов).")
    return value


class Database:
    def __init__(self, path: str | Path = DB_PATH) -> None:
        self.path = Path(path)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self) -> None:
        try:
            self.conn.close()
        except sqlite3.Error:
            pass

    # ------------------------------------------------------------ группы
    def get_groups(self) -> list[dict]:
        """Все группы с количеством студентов, по алфавиту."""
        rows = self.conn.execute(
            """SELECT g.id, g.name, COUNT(s.id) AS students_count
               FROM "groups" g LEFT JOIN students s ON s.group_id = g.id
               GROUP BY g.id"""
        ).fetchall()
        result = [dict(r) for r in rows]
        result.sort(key=lambda r: r["name"].casefold())
        return result

    def _group_name_taken(self, name: str, exclude_id: int | None = None) -> bool:
        key = name.casefold()
        for row in self.conn.execute('SELECT id, name FROM "groups"'):
            if row["id"] != exclude_id and row["name"].casefold() == key:
                return True
        return False

    def add_group(self, name: str) -> int:
        name = _clean(name, "Название группы")
        if self._group_name_taken(name):
            raise DatabaseError("Группа с таким названием уже существует.")
        with self.conn:
            cur = self.conn.execute('INSERT INTO "groups"(name) VALUES (?)', (name,))
        return int(cur.lastrowid)

    def rename_group(self, group_id: int, name: str) -> None:
        name = _clean(name, "Название группы")
        if self._group_name_taken(name, exclude_id=group_id):
            raise DatabaseError("Группа с таким названием уже существует.")
        with self.conn:
            cur = self.conn.execute(
                'UPDATE "groups" SET name = ? WHERE id = ?', (name, group_id)
            )
        if cur.rowcount == 0:
            raise DatabaseError("Группа не найдена.")

    def delete_group(self, group_id: int) -> None:
        """Удаляет только пустую группу, чтобы не потерять студентов и баллы."""
        count = self.conn.execute(
            "SELECT COUNT(*) FROM students WHERE group_id = ?", (group_id,)
        ).fetchone()[0]
        if count:
            raise DatabaseError(
                f"В группе есть студенты ({count}). Сначала переведите их "
                "в другую группу или удалите."
            )
        with self.conn:
            self.conn.execute('DELETE FROM "groups" WHERE id = ?', (group_id,))

    # --------------------------------------------------------- студенты
    def _ensure_group(self, group_id: int | None) -> None:
        if group_id is None:
            raise DatabaseError("Выберите учебную группу.")
        exists = self.conn.execute(
            'SELECT 1 FROM "groups" WHERE id = ?', (group_id,)
        ).fetchone()
        if not exists:
            raise DatabaseError("Выбранная группа не найдена.")

    def get_students(self, search: str = "", group_id: int | None = None) -> list[dict]:
        """Студенты с названием группы. Поиск по ФИО без учёта регистра."""
        sql = (
            "SELECT s.id, s.full_name, s.group_id, g.name AS group_name "
            'FROM students s JOIN "groups" g ON g.id = s.group_id'
        )
        params: list = []
        if group_id is not None:
            sql += " WHERE s.group_id = ?"
            params.append(group_id)
        rows = [dict(r) for r in self.conn.execute(sql, params).fetchall()]
        query = " ".join((search or "").split()).casefold()
        if query:
            rows = [r for r in rows if query in r["full_name"].casefold()]
        rows.sort(key=lambda r: r["full_name"].casefold())
        return rows

    def add_student(self, full_name: str, group_id: int | None) -> int:
        full_name = _clean(full_name, "ФИО студента")
        self._ensure_group(group_id)
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO students(full_name, group_id) VALUES (?, ?)",
                (full_name, group_id),
            )
        return int(cur.lastrowid)

    def update_student(self, student_id: int, full_name: str, group_id: int | None) -> None:
        full_name = _clean(full_name, "ФИО студента")
        self._ensure_group(group_id)
        with self.conn:
            cur = self.conn.execute(
                "UPDATE students SET full_name = ?, group_id = ? WHERE id = ?",
                (full_name, group_id, student_id),
            )
        if cur.rowcount == 0:
            raise DatabaseError("Студент не найден.")

    def delete_student(self, student_id: int) -> None:
        """Удаляет студента вместе с его историей баллов (ON DELETE CASCADE)."""
        with self.conn:
            self.conn.execute("DELETE FROM students WHERE id = ?", (student_id,))

    # ------------------------------------------------------------ баллы
    def add_score(self, student_id: int, points: int) -> int:
        """Записывает начисление/списание и возвращает новую сумму баллов."""
        if not isinstance(points, int) or points == 0:
            raise DatabaseError("Некорректное количество баллов.")
        try:
            with self.conn:
                self.conn.execute(
                    "INSERT INTO scores(student_id, points) VALUES (?, ?)",
                    (student_id, points),
                )
        except sqlite3.IntegrityError:
            raise DatabaseError("Студент не найден.") from None
        return self.get_total(student_id)

    def get_total(self, student_id: int) -> int:
        row = self.conn.execute(
            "SELECT COALESCE(SUM(points), 0) FROM scores WHERE student_id = ?",
            (student_id,),
        ).fetchone()
        return int(row[0])

    def get_history(self, student_id: int, limit: int = 200) -> list[dict]:
        """История операций студента, новые сверху."""
        rows = self.conn.execute(
            "SELECT id, points, created_at FROM scores "
            "WHERE student_id = ? ORDER BY id DESC LIMIT ?",
            (student_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_students_with_totals(self, group_id: int | None = None) -> list[dict]:
        """Студенты с суммой баллов (для страницы оценивания)."""
        sql = (
            "SELECT s.id, s.full_name, s.group_id, COALESCE(SUM(sc.points), 0) AS total "
            "FROM students s LEFT JOIN scores sc ON sc.student_id = s.id"
        )
        params: list = []
        if group_id is not None:
            sql += " WHERE s.group_id = ?"
            params.append(group_id)
        sql += " GROUP BY s.id"
        rows = [dict(r) for r in self.conn.execute(sql, params).fetchall()]
        rows.sort(key=lambda r: r["full_name"].casefold())
        return rows

    def get_recent_scores(self, limit: int = 8) -> list[dict]:
        """Последние начисления/списания по всем студентам (для Dashboard)."""
        rows = self.conn.execute(
            "SELECT sc.id, sc.points, sc.created_at, s.full_name, g.name AS group_name "
            "FROM scores sc JOIN students s ON s.id = sc.student_id "
            'JOIN "groups" g ON g.id = s.group_id '
            "ORDER BY sc.id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

    # ------------------------------------------------------- статистика
    def get_stats(self) -> dict:
        q = self.conn.execute
        return {
            "students": q("SELECT COUNT(*) FROM students").fetchone()[0],
            "groups": q('SELECT COUNT(*) FROM "groups"').fetchone()[0],
            "total_points": q("SELECT COALESCE(SUM(points), 0) FROM scores").fetchone()[0],
            "evaluations": q("SELECT COUNT(*) FROM scores").fetchone()[0],
        }
