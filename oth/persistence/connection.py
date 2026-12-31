"""SQLite 连接管理、数据库初始化与时间戳。"""
import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "app.db")


@contextmanager
def get_conn():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    from domain.presets import DEFAULT_CONTAINERS, SAMPLE_SOFA
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS container_types (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                length REAL NOT NULL,
                width REAL NOT NULL,
                height REAL NOT NULL,
                max_weight REAL NOT NULL,
                door_width REAL DEFAULT 2340,
                door_height REAL DEFAULT 2280,
                note TEXT DEFAULT '',
                builtin INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS products (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                parts_json TEXT NOT NULL,
                note TEXT DEFAULT '',
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS calculations (
                id TEXT PRIMARY KEY,
                title TEXT,
                input_json TEXT NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT
            );
        """)
        cnt = conn.execute("SELECT COUNT(*) FROM container_types").fetchone()[0]
        if cnt == 0:
            for c in DEFAULT_CONTAINERS:
                conn.execute(
                    """INSERT INTO container_types
                       (id,name,length,width,height,max_weight,door_width,door_height,note,builtin)
                       VALUES (?,?,?,?,?,?,?,?,?,1)""",
                    (c["id"], c["name"], c["length"], c["width"], c["height"],
                     c["max_weight"], c["door_width"], c["door_height"], c["note"]),
                )
        cnt = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        sample_json = json.dumps(SAMPLE_SOFA["parts"], ensure_ascii=False)
        if cnt == 0:
            conn.execute(
                "INSERT INTO products (id,name,parts_json,note,created_at) VALUES (?,?,?,?,?)",
                (uuid.uuid4().hex[:10], SAMPLE_SOFA["name"], sample_json, "", _now()),
            )
        else:
            # 同步内置示例产品的默认尺寸（如 D2 高 900 -> 850）
            conn.execute(
                "UPDATE products SET parts_json=? WHERE name=?",
                (sample_json, SAMPLE_SOFA["name"]),
            )


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
