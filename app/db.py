"""SQLite: foydalanuvchilar, urinishlar va har bir savolga javob."""
from __future__ import annotations

import json
import time

import aiosqlite

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY, full_name TEXT, grp TEXT, phone TEXT, username TEXT, created_at REAL);
CREATE TABLE IF NOT EXISTS attempts(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, mode TEXT, title TEXT, total INTEGER,
  correct INTEGER DEFAULT 0, answered INTEGER DEFAULT 0, points_per INTEGER DEFAULT 1,
  status TEXT DEFAULT 'active', started_at REAL, finished_at REAL);
CREATE TABLE IF NOT EXISTS items(
  attempt_id INTEGER, idx INTEGER, qid TEXT, level TEXT, topic TEXT, q TEXT, options TEXT,
  correct INTEGER, explanation TEXT, poll_id TEXT, chosen INTEGER, is_correct INTEGER, answered_at REAL,
  PRIMARY KEY(attempt_id, idx));
CREATE INDEX IF NOT EXISTS items_poll ON items(poll_id);
CREATE INDEX IF NOT EXISTS attempts_user ON attempts(user_id, status);
"""


class DB:
    def __init__(self, path: str):
        self.path = path
        self.conn: aiosqlite.Connection | None = None

    async def open(self):
        self.conn = await aiosqlite.connect(self.path)
        self.conn.row_factory = aiosqlite.Row
        await self.conn.executescript(SCHEMA)
        await self.conn.execute("PRAGMA journal_mode=WAL")
        await self.conn.commit()

    async def close(self):
        if self.conn:
            await self.conn.close()

    async def one(self, sql, *a):
        cur = await self.conn.execute(sql, a)
        return await cur.fetchone()

    async def all(self, sql, *a):
        cur = await self.conn.execute(sql, a)
        return await cur.fetchall()

    async def run(self, sql, *a):
        cur = await self.conn.execute(sql, a)
        await self.conn.commit()
        return cur.lastrowid

    # -- users
    async def get_user(self, uid):
        return await self.one("SELECT * FROM users WHERE id=?", uid)

    async def save_user(self, uid, full_name, grp, phone, username):
        await self.run("""INSERT INTO users(id, full_name, grp, phone, username, created_at) VALUES(?,?,?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET full_name=excluded.full_name, grp=excluded.grp,
            phone=excluded.phone, username=excluded.username""", uid, full_name, grp, phone, username, time.time())

    # -- attempts
    async def active_attempt(self, uid):
        return await self.one("SELECT * FROM attempts WHERE user_id=? AND status='active' ORDER BY id DESC LIMIT 1", uid)

    async def cancel_active(self, uid):
        await self.run("UPDATE attempts SET status='cancelled', finished_at=? WHERE user_id=? AND status='active'",
                       time.time(), uid)

    async def create_attempt(self, uid, mode, title, questions, points_per):
        aid = await self.run("INSERT INTO attempts(user_id, mode, title, total, points_per, started_at) VALUES(?,?,?,?,?,?)",
                             uid, mode, title, len(questions), points_per, time.time())
        await self.conn.executemany(
            "INSERT INTO items(attempt_id, idx, qid, level, topic, q, options, correct, explanation) VALUES(?,?,?,?,?,?,?,?,?)",
            [(aid, i, q.id, q.level, q.topic, q.q, json.dumps(q.options, ensure_ascii=False), q.correct, q.explanation)
             for i, q in enumerate(questions)])
        await self.conn.commit()
        return aid

    async def item(self, aid, idx):
        return await self.one("SELECT * FROM items WHERE attempt_id=? AND idx=?", aid, idx)

    async def item_by_poll(self, poll_id):
        return await self.one("SELECT * FROM items WHERE poll_id=?", poll_id)

    async def set_poll(self, aid, idx, poll_id):
        await self.run("UPDATE items SET poll_id=? WHERE attempt_id=? AND idx=?", poll_id, aid, idx)

    async def answer(self, aid, idx, chosen, ok) -> bool:
        """Javobni yozadi. Avval javob berilgan bo'lsa False qaytaradi."""
        cur = await self.conn.execute(
            "UPDATE items SET chosen=?, is_correct=?, answered_at=? WHERE attempt_id=? AND idx=? AND chosen IS NULL",
            (chosen, int(ok), time.time(), aid, idx))
        if cur.rowcount == 0:
            await self.conn.commit()
            return False
        await self.conn.execute("UPDATE attempts SET answered=answered+1, correct=correct+? WHERE id=?", (int(ok), aid))
        await self.conn.commit()
        return True

    async def attempt(self, aid):
        return await self.one("SELECT * FROM attempts WHERE id=?", aid)

    async def finish(self, aid, status="finished"):
        await self.run("UPDATE attempts SET status=?, finished_at=? WHERE id=? AND status='active'", status, time.time(), aid)

    async def level_stats(self, aid=None, uid=None):
        if aid is not None:
            rows = await self.all("""SELECT level, COUNT(*) n, SUM(is_correct) ok FROM items
                WHERE attempt_id=? AND chosen IS NOT NULL GROUP BY level""", aid)
        else:
            rows = await self.all("""SELECT i.level, COUNT(*) n, SUM(i.is_correct) ok FROM items i
                JOIN attempts a ON a.id=i.attempt_id WHERE a.user_id=? AND i.chosen IS NOT NULL GROUP BY i.level""", uid)
        return {r["level"]: (r["ok"] or 0, r["n"]) for r in rows}

    async def weak_topics(self, uid, limit=3):
        return await self.all("""SELECT i.topic, COUNT(*) n, SUM(1 - i.is_correct) bad FROM items i
            JOIN attempts a ON a.id=i.attempt_id WHERE a.user_id=? AND i.chosen IS NOT NULL AND i.topic != ''
            GROUP BY i.topic HAVING bad > 0 ORDER BY CAST(bad AS REAL)/n DESC, bad DESC LIMIT ?""", uid, limit)

    async def history(self, uid, limit=10):
        return await self.all("""SELECT * FROM attempts WHERE user_id=? AND status IN ('finished','stopped')
            AND answered > 0 ORDER BY id DESC LIMIT ?""", uid, limit)

    async def rating(self):
        """Faqat oxirigacha ishlangan testlar: ko'p ishlagan yuqorida, teng bo'lsa o'rtacha natija bo'yicha."""
        return await self.all("""SELECT u.id, u.full_name, u.grp, COUNT(a.id) n,
            AVG(100.0*a.correct/a.total) avg, MAX(a.correct*a.points_per) best_pts, MAX(a.total*a.points_per) max_pts
            FROM users u JOIN attempts a ON a.user_id=u.id AND a.status='finished'
            GROUP BY u.id ORDER BY n DESC, avg DESC, u.full_name""")

    async def summary(self, uid):
        return await self.one("""SELECT COUNT(*) n, AVG(100.0*correct/answered) avg, MAX(100.0*correct/total) best
            FROM attempts WHERE user_id=? AND status IN ('finished','stopped') AND answered > 0""", uid)
