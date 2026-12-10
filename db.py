import sqlite3, time, os
from config import DB_PATH, FLOPS_PER_TOKEN, WH_PER_1K_TOKENS

os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)


def _c():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS events(
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, original TEXT, optimized TEXT,
        orig_tokens INT, opt_tokens INT, mode TEXT, status TEXT)""")
    return c


def add(original, optimized, ot, pt, mode, status) -> int:
    with _c() as c:
        return c.execute("INSERT INTO events(ts,original,optimized,orig_tokens,opt_tokens,mode,status)"
                         " VALUES(?,?,?,?,?,?,?)",
                         (time.time(), original, optimized, ot, pt, mode, status)).lastrowid


def get(i):
    with _c() as c:
        return c.execute("SELECT * FROM events WHERE id=?", (i,)).fetchone()


def set_status(i, status):
    with _c() as c:
        c.execute("UPDATE events SET status=? WHERE id=?", (status, i))


def stats() -> dict:
    with _c() as c:
        t = c.execute("""SELECT COUNT(*) n, COALESCE(SUM(orig_tokens),0) seen FROM events""").fetchone()
        a = c.execute("""SELECT COUNT(*) n, COALESCE(SUM(orig_tokens-opt_tokens),0) saved,
                         COALESCE(SUM(orig_tokens),0) orig FROM events WHERE status='approved'""").fetchone()
        p = c.execute("""SELECT COALESCE(SUM(orig_tokens-opt_tokens),0) s FROM events
                         WHERE status='pending'""").fetchone()
        days = c.execute("""SELECT date(ts,'unixepoch','localtime') d,
                            SUM(orig_tokens-opt_tokens) saved FROM events WHERE status='approved'
                            GROUP BY d ORDER BY d DESC LIMIT 14""").fetchall()
        rec = c.execute("""SELECT id,ts,original,optimized,orig_tokens,opt_tokens,status FROM events
                           WHERE optimized IS NOT NULL ORDER BY id DESC LIMIT 15""").fetchall()
    saved = a["saved"]
    return {"prompts_seen": t["n"], "tokens_seen": t["seen"],
            "approved_prompts": a["n"], "tokens_saved": saved,
            "reduction_pct": round(saved / a["orig"] * 100, 2) if a["orig"] else 0,
            "pending_tokens": p["s"],
            "flops_saved": saved * FLOPS_PER_TOKEN,
            "wh_saved": round(saved / 1000 * WH_PER_1K_TOKENS, 4),
            "daily": [dict(d) for d in reversed(days)],
            "recent": [dict(r) for r in rec],
            "assumptions": {"flops_per_token": FLOPS_PER_TOKEN, "wh_per_1k": WH_PER_1K_TOKENS}}
