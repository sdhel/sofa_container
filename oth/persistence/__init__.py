"""持久化层：SQLite 柜型/产品/历史仓储。"""
from .connection import BASE_DIR, DATA_DIR, DB_PATH, get_conn, init_db, _now
from .containers import (
    _row_to_container, list_containers, get_container_map,
    save_container, delete_container, reset_container_presets,
)
from .products import list_products, get_product, save_product, delete_product
from .history import save_calculation, list_calculations, get_calculation, delete_calculation

__all__ = [
    "BASE_DIR", "DATA_DIR", "DB_PATH", "get_conn", "init_db", "_now",
    "_row_to_container", "list_containers", "get_container_map",
    "save_container", "delete_container", "reset_container_presets",
    "list_products", "get_product", "save_product", "delete_product",
    "save_calculation", "list_calculations", "get_calculation", "delete_calculation",
]
