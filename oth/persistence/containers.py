"""货柜规格（预设与自定义）仓储。"""
import uuid
from typing import Any, Dict, List

from .connection import get_conn


def _row_to_container(row) -> Dict[str, Any]:
    d = dict(row)
    d["builtin"] = bool(d.get("builtin"))
    d["volume_m3"] = round(d["length"] * d["width"] * d["height"] / 1e9, 3)
    return d


def list_containers() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM container_types ORDER BY builtin DESC, length, name").fetchall()
    return [_row_to_container(r) for r in rows]


def get_container_map():
    from domain.models import dict_to_container
    return {c["id"]: dict_to_container(c) for c in list_containers()}


def save_container(d: Dict[str, Any]) -> Dict[str, Any]:
    cid = str(d.get("id") or "").strip() or uuid.uuid4().hex[:10]
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO container_types
               (id,name,length,width,height,max_weight,door_width,door_height,note,builtin)
               VALUES (?,?,?,?,?,?,?,?,?,0)
               ON CONFLICT(id) DO UPDATE SET
                 name=excluded.name, length=excluded.length, width=excluded.width,
                 height=excluded.height, max_weight=excluded.max_weight,
                 door_width=excluded.door_width, door_height=excluded.door_height,
                 note=excluded.note""",
            (cid, str(d["name"]), float(d["length"]), float(d["width"]), float(d["height"]),
             float(d["max_weight"]), float(d.get("door_width", 2340) or 2340),
             float(d.get("door_height", 2280) or 2280), str(d.get("note", ""))),
        )
    return next(c for c in list_containers() if c["id"] == cid)


def delete_container(cid: str):
    with get_conn() as conn:
        conn.execute("DELETE FROM container_types WHERE id=?", (cid,))


def reset_container_presets():
    from domain.presets import DEFAULT_CONTAINERS
    with get_conn() as conn:
        conn.execute("DELETE FROM container_types WHERE builtin=1")
        for c in DEFAULT_CONTAINERS:
            conn.execute(
                """INSERT INTO container_types
                   (id,name,length,width,height,max_weight,door_width,door_height,note,builtin)
                   VALUES (?,?,?,?,?,?,?,?,?,1)""",
                (c["id"], c["name"], c["length"], c["width"], c["height"],
                 c["max_weight"], c["door_width"], c["door_height"], c["note"]),
            )
