import sqlite3
from pathlib import Path

DB = Path(__file__).parent / "database" / "oxide.db"

def connect():
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as c:
        c.execute("""
        CREATE TABLE IF NOT EXISTS news(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message_id INTEGER UNIQUE,
            content_type TEXT,
            text TEXT,
            file_id TEXT,
            created_at INTEGER
        )""")
        c.execute("""
        CREATE TABLE IF NOT EXISTS loot(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            server TEXT NOT NULL,
            map_name TEXT,
            location TEXT,
            door_code TEXT,
            description TEXT,
            photo_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")

def save_news(message_id, content_type, text, file_id, created_at):
    with connect() as c:
        c.execute("""
        INSERT OR REPLACE INTO news
        (message_id,content_type,text,file_id,created_at)
        VALUES(?,?,?,?,?)
        """, (message_id, content_type, text, file_id, created_at))

def latest_news(limit=3):
    with connect() as c:
        return c.execute(
            "SELECT * FROM news ORDER BY message_id DESC LIMIT ?",
            (limit,)
        ).fetchall()

def add_loot(server, map_name, location, code, description, photo):
    with connect() as c:
        cur = c.execute("""
        INSERT INTO loot(server,map_name,location,door_code,description,photo_id)
        VALUES(?,?,?,?,?,?)
        """, (server,map_name,location,code,description,photo))
        return cur.lastrowid

def get_loot(limit=30):
    with connect() as c:
        return c.execute(
            "SELECT * FROM loot ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()

def get_loot_by_id(item_id):
    with connect() as c:
        return c.execute(
            "SELECT * FROM loot WHERE id=?", (item_id,)
        ).fetchone()

def delete_loot(item_id):
    with connect() as c:
        cur = c.execute("DELETE FROM loot WHERE id=?", (item_id,))
        return cur.rowcount > 0


# OXIDE_USER_SUBSCRIBERS_V1
def register_user(user_id, first_name="", username=""):
    with connect() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS bot_users(
                user_id INTEGER PRIMARY KEY,
                first_name TEXT,
                username TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        c.execute("""
            INSERT INTO bot_users(user_id, first_name, username)
            VALUES(?,?,?)
            ON CONFLICT(user_id) DO UPDATE SET
                first_name=excluded.first_name,
                username=excluded.username
        """, (user_id, first_name, username))


def get_user_ids():
    with connect() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS bot_users(
                user_id INTEGER PRIMARY KEY,
                first_name TEXT,
                username TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        rows = c.execute(
            "SELECT user_id FROM bot_users"
        ).fetchall()
        return [row["user_id"] for row in rows]


# OXIDE_MISSION_SYSTEM_V1
def mission_is_done(user_id, mission_key):
    with connect() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS mission_progress(
                user_id INTEGER NOT NULL,
                mission_key TEXT NOT NULL,
                completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(user_id, mission_key)
            )
        """)
        row = c.execute("""
            SELECT 1 FROM mission_progress
            WHERE user_id=? AND mission_key=?
        """, (user_id, mission_key)).fetchone()
        return row is not None


def complete_mission(user_id, mission_key):
    with connect() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS mission_progress(
                user_id INTEGER NOT NULL,
                mission_key TEXT NOT NULL,
                completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(user_id, mission_key)
            )
        """)
        c.execute("""
            INSERT OR IGNORE INTO mission_progress(user_id, mission_key)
            VALUES(?, ?)
        """, (user_id, mission_key))


# OXIDE_ADMIN_MANAGER_V1
def _ensure_admins_table():
    with connect() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS admins(
                user_id INTEGER PRIMARY KEY,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

def is_admin(user_id):
    _ensure_admins_table()
    with connect() as c:
        return c.execute(
            "SELECT 1 FROM admins WHERE user_id=?",
            (int(user_id),)
        ).fetchone() is not None

def add_admin(user_id):
    _ensure_admins_table()
    with connect() as c:
        cur = c.execute(
            "INSERT OR IGNORE INTO admins(user_id) VALUES(?)",
            (int(user_id),)
        )
        return cur.rowcount > 0

def get_admins():
    _ensure_admins_table()
    with connect() as c:
        return [
            row["user_id"]
            for row in c.execute(
                "SELECT user_id FROM admins ORDER BY added_at DESC"
            ).fetchall()
        ]

def remove_admin(user_id):
    _ensure_admins_table()
    with connect() as c:
        cur = c.execute(
            "DELETE FROM admins WHERE user_id=?",
            (int(user_id),)
        )
        return cur.rowcount > 0


# OXIDE_BROADCAST_MANAGER_V1
def set_broadcast_optout(user_id, opted_out=True):
    with connect() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS broadcast_optouts(
                user_id INTEGER PRIMARY KEY,
                opted_out INTEGER NOT NULL DEFAULT 1
            )
        """)
        c.execute("""
            INSERT INTO broadcast_optouts(user_id, opted_out)
            VALUES(?, ?)
            ON CONFLICT(user_id) DO UPDATE SET opted_out=excluded.opted_out
        """, (int(user_id), 1 if opted_out else 0))

def get_broadcast_user_ids():
    with connect() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS broadcast_optouts(
                user_id INTEGER PRIMARY KEY,
                opted_out INTEGER NOT NULL DEFAULT 1
            )
        """)
        rows = c.execute("""
            SELECT u.user_id
            FROM bot_users u
            LEFT JOIN broadcast_optouts o ON o.user_id=u.user_id
            WHERE COALESCE(o.opted_out, 0)=0
            ORDER BY u.user_id
        """).fetchall()
        return [row["user_id"] for row in rows]
