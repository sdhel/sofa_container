"""沙发产品/部件模板仓储。"""
import json
import uuid
from typing import Any, Dict, List, Optional

from .connection import get_conn, _now


def list_products() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM products ORDER BY created_at DESC").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["parts"] = json.loads(d.pop("parts_json"))
        out.append(d)
    return out


def get_product(pid: str) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    if not row:
        return None
    d = dict(row)
    d["parts"] = json.loads(d.pop("parts_json"))
    return d


def save_product(d: Dict[str, Any]) -> Dict[str, Any]:
    pid = str(d.get("id") or "").strip() or uuid.uuid4().hex[:10]
    parts_json = json.dumps(d.get("parts", []), ensure_ascii=False)
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO products (id,name,parts_json,note,created_at) VALUES (?,?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET name=excluded.name,
                 parts_json=excluded.parts_json, note=excluded.note""",
            (pid, str(d.get("name", "未命名沙发")), parts_json, str(d.get("note", "")), _now()),
        )
    return get_product(pid)


def delete_product(pid: str):
    with get_conn() as conn:
        conn.execute("DELETE FROM products WHERE id=?", (pid,))
