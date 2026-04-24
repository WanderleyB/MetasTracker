import sqlite3
from calendar import monthrange
from datetime import date, datetime
from pathlib import Path

from .models import CheckIn, Frequency, Goal, GoalProgress, Unit

DB_PATH = Path(__file__).parent.parent / "data" / "metas.db"


def _get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    with _get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS goals (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL,
                description TEXT    NOT NULL DEFAULT '',
                target_value REAL   NOT NULL,
                unit        TEXT    NOT NULL,
                frequency   TEXT    NOT NULL DEFAULT 'diário',
                year        INTEGER NOT NULL,
                month       INTEGER NOT NULL,
                active      INTEGER NOT NULL DEFAULT 1,
                created_at  TEXT    NOT NULL
            );

            CREATE TABLE IF NOT EXISTS check_ins (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                goal_id     INTEGER NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
                date        TEXT    NOT NULL,
                done        INTEGER NOT NULL DEFAULT 1,
                notes       TEXT    NOT NULL DEFAULT '',
                created_at  TEXT    NOT NULL,
                UNIQUE(goal_id, date)
            );
        """)


def _row_to_goal(row: sqlite3.Row) -> Goal:
    return Goal(
        id=row["id"],
        name=row["name"],
        description=row["description"],
        target_value=row["target_value"],
        unit=Unit(row["unit"]),
        frequency=Frequency(row["frequency"]),
        year=row["year"],
        month=row["month"],
        active=bool(row["active"]),
        created_at=datetime.fromisoformat(row["created_at"]),
    )


def _row_to_checkin(row: sqlite3.Row) -> CheckIn:
    return CheckIn(
        id=row["id"],
        goal_id=row["goal_id"],
        date=date.fromisoformat(row["date"]),
        done=bool(row["done"]),
        notes=row["notes"],
        created_at=datetime.fromisoformat(row["created_at"]),
    )


# ── Goals ────────────────────────────────────────────────────────────────────

def create_goal(goal: Goal) -> Goal:
    with _get_connection() as conn:
        cursor = conn.execute(
            """INSERT INTO goals (name, description, target_value, unit, frequency, year, month, active, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                goal.name, goal.description, goal.target_value,
                goal.unit.value, goal.frequency.value,
                goal.year, goal.month, int(goal.active),
                goal.created_at.isoformat(),
            ),
        )
        goal.id = cursor.lastrowid
        return goal


def list_goals(year: int | None = None, month: int | None = None, active_only: bool = True) -> list[Goal]:
    query = "SELECT * FROM goals WHERE 1=1"
    params: list = []
    if active_only:
        query += " AND active = 1"
    if year is not None:
        query += " AND year = ?"
        params.append(year)
    if month is not None:
        query += " AND month = ?"
        params.append(month)
    query += " ORDER BY year DESC, month DESC, name"
    with _get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_goal(r) for r in rows]


def get_goal(goal_id: int) -> Goal | None:
    with _get_connection() as conn:
        row = conn.execute("SELECT * FROM goals WHERE id = ?", (goal_id,)).fetchone()
    return _row_to_goal(row) if row else None


def deactivate_goal(goal_id: int) -> None:
    with _get_connection() as conn:
        conn.execute("UPDATE goals SET active = 0 WHERE id = ?", (goal_id,))


def delete_goal(goal_id: int) -> None:
    with _get_connection() as conn:
        conn.execute("DELETE FROM goals WHERE id = ?", (goal_id,))


# ── Check-ins ────────────────────────────────────────────────────────────────

def toggle_checkin(goal_id: int, target_date: date, notes: str = "") -> tuple[CheckIn, bool]:
    """Marca ou desmarca o check-in. Retorna (checkin, foi_marcado)."""
    with _get_connection() as conn:
        existing = conn.execute(
            "SELECT * FROM check_ins WHERE goal_id = ? AND date = ?",
            (goal_id, target_date.isoformat()),
        ).fetchone()

        if existing:
            new_done = not bool(existing["done"])
            conn.execute(
                "UPDATE check_ins SET done = ?, notes = ? WHERE id = ?",
                (int(new_done), notes or existing["notes"], existing["id"]),
            )
            checkin = CheckIn(
                id=existing["id"],
                goal_id=goal_id,
                date=target_date,
                done=new_done,
                notes=notes or existing["notes"],
                created_at=datetime.fromisoformat(existing["created_at"]),
            )
            return checkin, new_done
        else:
            now = datetime.now()
            cursor = conn.execute(
                "INSERT INTO check_ins (goal_id, date, done, notes, created_at) VALUES (?, ?, ?, ?, ?)",
                (goal_id, target_date.isoformat(), 1, notes, now.isoformat()),
            )
            checkin = CheckIn(id=cursor.lastrowid, goal_id=goal_id, date=target_date, done=True, notes=notes, created_at=now)
            return checkin, True


def get_checkins_for_month(goal_id: int, year: int, month: int) -> list[CheckIn]:
    with _get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM check_ins WHERE goal_id = ? AND date LIKE ? ORDER BY date",
            (goal_id, f"{year}-{month:02d}-%"),
        ).fetchall()
    return [_row_to_checkin(r) for r in rows]


def get_checkin_for_date(goal_id: int, target_date: date) -> CheckIn | None:
    with _get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM check_ins WHERE goal_id = ? AND date = ?",
            (goal_id, target_date.isoformat()),
        ).fetchone()
    return _row_to_checkin(row) if row else None


# ── Progress ─────────────────────────────────────────────────────────────────

def get_goal_progress(goal: Goal) -> GoalProgress:
    today = date.today()
    check_ins = get_checkins_for_month(goal.id, goal.year, goal.month)  # type: ignore[arg-type]

    _, days_in_month = monthrange(goal.year, goal.month)
    current_month = (goal.year, goal.month) == (today.year, today.month)
    total_days = today.day if current_month else days_in_month

    completed_days = sum(1 for c in check_ins if c.done)
    return GoalProgress(goal=goal, total_days=total_days, completed_days=completed_days, check_ins=check_ins)
