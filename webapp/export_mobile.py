"""
Exporta un catálogo estático 100% seguro (sin credenciales, sin rutas locales de Windows,
sin STLs ni renders pesados) hacia docs/ para publicarlo en GitHub Pages.
"""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
DB_PATH = BASE_DIR / "data" / "library.db"
COVERS_SRC_DIR = BASE_DIR / "data" / "covers"
DOCS_DIR = ROOT_DIR / "docs"
DOCS_DATA_DIR = DOCS_DIR / "data"
DOCS_COVERS_DIR = DOCS_DIR / "covers"


def export_mobile_catalog() -> dict:
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"No existe la base de datos: {DB_PATH}")

    DOCS_DATA_DIR.mkdir(parents=True, exist_ok=True)
    if DOCS_COVERS_DIR.exists():
        shutil.rmtree(DOCS_COVERS_DIR)
    DOCS_COVERS_DIR.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row

    rows = conn.execute(
        """
        SELECT id, view_mode, name, creator, collection_name, faction, troop_type,
               cover_thumb, tags_json, support_modes_json, has_3mf, stl_count, total_size_mb
        FROM models
        ORDER BY creator COLLATE NOCASE, name COLLATE NOCASE
        """
    ).fetchall()
    conn.close()

    copied_covers: set[str] = set()
    items: list[dict] = []

    for row in rows:
        cover_rel = ""
        thumb = (row["cover_thumb"] or "").strip()
        if thumb:
            src_cover = COVERS_SRC_DIR / thumb
            if src_cover.is_file():
                if thumb not in copied_covers:
                    dst_cover = DOCS_COVERS_DIR / thumb
                    dst_cover.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_cover, dst_cover)
                    copied_covers.add(thumb)
                cover_rel = f"covers/{thumb}"

        try:
            tags = json.loads(row["tags_json"] or "[]")
        except Exception:
            tags = []
        try:
            support_modes = json.loads(row["support_modes_json"] or "[]")
        except Exception:
            support_modes = []

        items.append(
            {
                "id": row["id"],
                "v": 1 if row["view_mode"] == "smart" else 0,
                "n": row["name"] or "",
                "c": row["creator"] or "",
                "col": row["collection_name"] or "",
                "f": row["faction"] or "",
                "t": row["troop_type"] or "",
                "img": cover_rel,
                "tags": tags,
                "sup": support_modes,
                "m3f": bool(row["has_3mf"]),
                "stl": int(row["stl_count"] or 0),
                "mb": round(float(row["total_size_mb"] or 0.0), 1),
            }
        )

    payload = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "counts": {
            "smart": sum(1 for x in items if x["v"] == 1),
            "orynt": sum(1 for x in items if x["v"] == 0),
            "covers": len(copied_covers),
        },
        "items": items,
    }

    out_json = DOCS_DATA_DIR / "catalog.json"
    out_json.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # .nojekyll para que GitHub Pages sirva todo sin filtrar
    (DOCS_DIR / ".nojekyll").write_text("", encoding="utf-8")

    total_mb = sum(f.stat().st_size for f in DOCS_DIR.rglob("*") if f.is_file()) / (1024 * 1024)
    return {
        "smart": payload["counts"]["smart"],
        "orynt": payload["counts"]["orynt"],
        "covers_copied": len(copied_covers),
        "catalog_json_kb": round(out_json.stat().st_size / 1024, 1),
        "docs_total_mb": round(total_mb, 2),
    }


if __name__ == "__main__":
    print(json.dumps(export_mobile_catalog(), indent=2, ensure_ascii=False))
