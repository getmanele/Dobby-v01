import aiosqlite
from typing import Optional, List, Tuple, Any
from datetime import date

SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY,
  chat_id INTEGER UNIQUE NOT NULL,
  tz TEXT NOT NULL DEFAULT 'Europe/Warsaw'
);

CREATE TABLE IF NOT EXISTS plans (
  id INTEGER PRIMARY KEY,
  user_id INTEGER NOT NULL,
  title TEXT NOT NULL,
  hour INTEGER NOT NULL,
  minute INTEGER NOT NULL,
  recurrence TEXT NOT NULL,
  day_of_week INTEGER,
  day_of_month INTEGER,
  FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS completions (
  id INTEGER PRIMARY KEY,
  plan_id INTEGER NOT NULL,
  completed_on DATE NOT NULL,
  status INTEGER NOT NULL DEFAULT 1, -- 1 done, 0 not done
  UNIQUE(plan_id, completed_on),
  FOREIGN KEY(plan_id) REFERENCES plans(id) ON DELETE CASCADE
);
"""


class Database:
    def __init__(self, path: str = "bot.db") -> None:
        self.path = path

    async def init(self) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.executescript(SCHEMA)
            await db.commit()

    async def get_or_create_user(self, chat_id: int, tz: str = "Europe/Warsaw") -> int:
        async with aiosqlite.connect(self.path) as db:
            async with db.execute("SELECT id FROM users WHERE chat_id=?", (chat_id,)) as cur:
                row = await cur.fetchone()
            if row:
                return row[0]
            await db.execute("INSERT INTO users(chat_id, tz) VALUES(?, ?)", (chat_id, tz))
            await db.commit()
            async with db.execute("SELECT id FROM users WHERE chat_id=?", (chat_id,)) as cur:
                row = await cur.fetchone()
            return row[0]

    async def add_plan(self, user_id: int, title: str, hour: int, minute: int, recurrence: str, day_of_week: Optional[int] = None, day_of_month: Optional[int] = None) -> int:
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "INSERT INTO plans(user_id, title, hour, minute, recurrence, day_of_week, day_of_month) VALUES(?,?,?,?,?,?,?)",
                (user_id, title, hour, minute, recurrence, day_of_week, day_of_month),
            )
            await db.commit()
            async with db.execute("SELECT last_insert_rowid()") as cur:
                row = await cur.fetchone()
            return int(row[0])

    async def list_plans_for_user(self, user_id: int) -> List[Tuple[Any, ...]]:
        async with aiosqlite.connect(self.path) as db:
            async with db.execute(
                "SELECT id, title, hour, minute, recurrence, day_of_week, day_of_month FROM plans WHERE user_id=? ORDER BY hour, minute",
                (user_id,),
            ) as cur:
                return await cur.fetchall()

    async def list_plans_for_today(self, user_id: int, today: date) -> List[Tuple[Any, ...]]:
        weekday = today.weekday()  # 0..6 Mon..Sun
        dom = today.day
        async with aiosqlite.connect(self.path) as db:
            async with db.execute(
                """
                SELECT p.id,
                       p.title,
                       p.hour,
                       p.minute,
                       p.recurrence,
                       COALESCE(c.status, 0) AS status
                FROM plans p
                LEFT JOIN completions c
                  ON c.plan_id = p.id AND c.completed_on = ?
                WHERE p.user_id=? AND (
                    p.recurrence = 'daily' OR
                    (p.recurrence = 'weekly' AND p.day_of_week = ?) OR
                    (p.recurrence = 'monthly' AND p.day_of_month = ?)
                )
                ORDER BY p.hour, p.minute
                """,
                (today.isoformat(), user_id, weekday, dom),
            ) as cur:
                return await cur.fetchall()

    async def toggle_completion(self, plan_id: int, on_date: date) -> int:
        async with aiosqlite.connect(self.path) as db:
            async with db.execute(
                "SELECT id, status FROM completions WHERE plan_id=? AND completed_on=?",
                (plan_id, on_date.isoformat()),
            ) as cur:
                row = await cur.fetchone()
            if row:
                cid, status = row
                new_status = 0 if status == 1 else 1
                await db.execute("UPDATE completions SET status=? WHERE id=?", (new_status, cid))
                await db.commit()
                return new_status
            await db.execute(
                "INSERT INTO completions(plan_id, completed_on, status) VALUES(?,?,1)",
                (plan_id, on_date.isoformat()),
            )
            await db.commit()
            return 1

    async def get_completion_status(self, plan_id: int, on_date: date) -> int:
        async with aiosqlite.connect(self.path) as db:
            async with db.execute(
                "SELECT status FROM completions WHERE plan_id=? AND completed_on=?",
                (plan_id, on_date.isoformat()),
            ) as cur:
                row = await cur.fetchone()
                return row[0] if row else 0

    async def get_user_by_id(self, user_id: int) -> Tuple[int, str]:
        async with aiosqlite.connect(self.path) as db:
            async with db.execute(
                "SELECT chat_id, tz FROM users WHERE id=?",
                (user_id,),
            ) as cur:
                row = await cur.fetchone()
                if not row:
                    raise ValueError("User not found")
                return int(row[0]), str(row[1])

    async def list_all_plans_with_users(self) -> List[Tuple[Any, ...]]:
        async with aiosqlite.connect(self.path) as db:
            async with db.execute(
                """
                SELECT p.id,
                       u.chat_id,
                       p.title,
                       p.hour,
                       p.minute,
                       p.recurrence,
                       p.day_of_week,
                       p.day_of_month,
                       u.tz
                  FROM plans p
                  JOIN users u ON u.id = p.user_id
                """
            ) as cur:
                return await cur.fetchall()
