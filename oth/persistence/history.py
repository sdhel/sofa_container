"""历史计算方案仓储。"""
import json
import uuid
from typing import Any, Dict, List, Optional

from .connection import get_conn, _now


def save_calculation(title: str, input_data: Dict[str, Any], result: Dict[str, Any]) -> str:
    cid = uuid.uuid4().hex[:12]
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO calculations (id,title,input_json,result_json,created_at) VALUES (?,?,?,?,?)",
            (cid, title, json.dumps(input_data, ensure_ascii=False),
             json.dumps(result, ensure_ascii=False), _now()),
        )
    return cid


def list_calculations() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id,title,created_at,result_json FROM calculations ORDER BY created_at DESC LIMIT 100"
        ).fetchall()
    out = []
    for r in rows:
        res = json.loads(r["result_json"])
        s = res.get("summary", {})
        out.append({
            "id": r["id"], "title": r["title"], "created_at": r["created_at"],
            "set_count": s.get("set_count"), "container_count": s.get("container_count"),
            "container_breakdown": s.get("container_breakdown"),
            "volume_utilization": s.get("volume_utilization"),
        })
    return out


def get_calculation(cid: str) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM calculations WHERE id=?", (cid,)).fetchone()
    if not row:
        return None
    return {
        "id": row["id"], "title": row["title"], "created_at": row["created_at"],
        "input": json.loads(row["input_json"]),
        "result": json.loads(row["result_json"]),
    }


def delete_calculation(cid: str):
    with get_conn() as conn:
        conn.execute("DELETE FROM calculations WHERE id=?", (cid,))
