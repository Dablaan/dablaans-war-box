"""FastAPI backend for the 3D STL Library, Telegram Queue & NAS Monitor."""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import sqlite3
import subprocess
import time
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import config
import indexer

app = FastAPI(title="Dablaan's War Box — Biblioteca 3D, Cola Telegram & NAS", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static assets and cached thumbnails
config.STATIC_DIR.mkdir(parents=True, exist_ok=True)
config.COVERS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(config.STATIC_DIR)), name="static")
app.mount("/covers-cache", StaticFiles(directory=str(config.COVERS_CACHE_DIR)), name="covers-cache")

_nas_cache: dict[str, Any] = {"ts": 0.0, "data": None}


def get_db() -> sqlite3.Connection:
    if not config.DB_PATH.is_file():
        indexer.rebuild_index()
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def safe_resolve_library_path(rel_path: str) -> Path:
    if not config.LIBRARY_DIR.is_dir():
        raise HTTPException(status_code=503, detail="Biblioteca local D:\\Biblioteca_3D no disponible")
    lib_root = config.LIBRARY_DIR.resolve()
    target = (lib_root / rel_path.lstrip("/\\")).resolve()
    if target != lib_root and lib_root not in target.parents:
        raise HTTPException(status_code=403, detail="Ruta fuera de la biblioteca permitida")
    if not target.exists():
        raise HTTPException(status_code=404, detail="Archivo o carpeta no encontrado")
    return target


@app.get("/", response_class=HTMLResponse)
def serve_index() -> HTMLResponse:
    index_file = config.STATIC_DIR / "index.html"
    if not index_file.is_file():
        return HTMLResponse("<h1>index.html no encontrado</h1>", status_code=404)
    return HTMLResponse(index_file.read_text(encoding="utf-8"))


@app.get("/api/meta")
def get_meta() -> dict[str, Any]:
    conn = get_db()
    try:
        meta_rows = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM meta")}

        def facets_for(view_mode: str) -> dict[str, Any]:
            creators = [
                {"name": r["creator"], "count": r["cnt"]}
                for r in conn.execute(
                    "SELECT creator, COUNT(*) as cnt FROM models WHERE view_mode=? GROUP BY creator ORDER BY creator",
                    (view_mode,),
                )
            ]
            collections = [
                {
                    "id": r["collection_name"] or r["collection_id"],
                    "name": r["collection_name"] or r["collection_id"],
                    "creator": r["creator"] or "",
                    "count": r["cnt"],
                }
                for r in conn.execute(
                    "SELECT MAX(collection_id) as collection_id, collection_name, creator, COUNT(*) as cnt FROM models WHERE view_mode=? AND collection_name != '' GROUP BY collection_name, creator ORDER BY collection_name",
                    (view_mode,),
                )
            ]
            troop_types = [
                {"name": r["troop_type"], "count": r["cnt"]}
                for r in conn.execute(
                    "SELECT troop_type, COUNT(*) as cnt FROM models WHERE view_mode=? GROUP BY troop_type ORDER BY cnt DESC",
                    (view_mode,),
                )
            ]
            stats = conn.execute(
                """
                SELECT COUNT(*) as total,
                       COALESCE(SUM(stl_count), 0) as total_stls,
                       COALESCE(SUM(total_size_mb), 0) as total_mb,
                       COALESCE(SUM(CASE WHEN cover_thumb IS NULL THEN 1 ELSE 0 END), 0) as missing_covers,
                       COALESCE(SUM(CASE WHEN cover_is_shared = 1 THEN 1 ELSE 0 END), 0) as shared_covers,
                       COALESCE(SUM(has_3mf), 0) as with_3mf
                FROM models WHERE view_mode=?
                """,
                (view_mode,),
            ).fetchone()
            return {
                "creators": creators,
                "collections": collections,
                "troop_types": troop_types,
                "stats": dict(stats) if stats else {},
            }

        return {
            "meta": meta_rows,
            "local_library_online": config.LIBRARY_DIR.is_dir(),
            "views": {
                "orynt": facets_for("orynt"),
                "smart": facets_for("smart"),
            },
        }
    finally:
        conn.close()


SEARCH_SYNONYM_GROUPS = [
    ["saurians", "saurian", "lizardmen", "lizardman", "cuetzpal", "seraphon"],
    ["orcs", "orc", "orruks", "greenskins"],
    ["undead", "mummified", "tomb kings", "skeleton", "skeletons"],
    ["dwarfs", "dwarf", "dwarves", "duardin", "magmhorin"],
]


def _expand_token_synonyms(token: str) -> list[str]:
    t = token.lower().strip()
    for grp in SEARCH_SYNONYM_GROUPS:
        if any(t == g or (len(t) >= 4 and t in g) for g in grp):
            return grp
    return [token]


@app.get("/api/models")
def list_models(
    view: str = Query("smart", pattern="^(orynt|smart)$"),
    q: str = Query("", max_length=200),
    creator: str = Query(""),
    collection: str = Query(""),
    support: str = Query(""),
    troop_type: str = Query(""),
    only_3mf: bool = Query(False),
    cover_filter: str = Query("", pattern="^(|missing|shared)$"),
    sort: str = Query("name", pattern="^(name|size|stls)$"),
    limit: int = Query(120, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    conn = get_db()
    try:
        where = ["view_mode = ?"]
        params: list[Any] = [view]

        if q.strip():
            for token in q.strip().split():
                syns = _expand_token_synonyms(token)
                or_clauses = []
                for s in syns:
                    like = f"%{s}%"
                    or_clauses.append("(name LIKE ? OR creator LIKE ? OR collection_name LIKE ? OR faction LIKE ? OR tags_json LIKE ? OR rel_path LIKE ?)")
                    params.extend([like, like, like, like, like, like])
                where.append("(" + " OR ".join(or_clauses) + ")")
        if creator:
            where.append("creator = ?")
            params.append(creator)
        if collection:
            where.append("(collection_id = ? OR collection_name = ?)")
            params.extend([collection, collection])
        if support:
            where.append("support_modes_json LIKE ?")
            params.append(f'%"{support}"%')
        if troop_type:
            where.append("troop_type = ?")
            params.append(troop_type)
        if only_3mf:
            where.append("has_3mf = 1")
        if cover_filter == "missing":
            where.append("cover_thumb IS NULL")
        elif cover_filter == "shared":
            where.append("cover_is_shared = 1")

        where_sql = " AND ".join(where)
        order_sql = {
            "name": "creator ASC, name ASC",
            "size": "total_size_mb DESC, name ASC",
            "stls": "stl_count DESC, name ASC",
        }[sort]

        total = conn.execute(f"SELECT COUNT(*) FROM models WHERE {where_sql}", params).fetchone()[0]
        rows = conn.execute(
            f"""
            SELECT id, view_mode, name, creator, collection_id, collection_name,
                   faction, troop_type, rel_path, cover_thumb, cover_is_shared,
                   tags_json, support_modes_json, has_3mf, stl_count, total_files, total_size_mb
            FROM models
            WHERE {where_sql}
            ORDER BY {order_sql}
            LIMIT ? OFFSET ?
            """,
            [*params, limit, offset],
        ).fetchall()

        items = []
        for r in rows:
            d = dict(r)
            d["tags"] = json.loads(d.pop("tags_json"))
            d["support_modes"] = json.loads(d.pop("support_modes_json"))
            d["cover_url"] = f"/covers-cache/{d['cover_thumb']}" if d["cover_thumb"] else None
            items.append(d)

        collection_cards = []
        if q.strip() and offset == 0 and not collection:
            from urllib.parse import quote
            col_where = ["view_mode = ?", "collection_name != ''"]
            col_params: list[Any] = [view]
            for token in q.strip().split():
                syns = _expand_token_synonyms(token)
                or_clauses = []
                for s in syns:
                    like = f"%{s}%"
                    or_clauses.append("(collection_name LIKE ? OR creator LIKE ?)")
                    col_params.extend([like, like])
                col_where.append("(" + " OR ".join(or_clauses) + ")")
            if creator:
                col_where.append("creator = ?")
                col_params.append(creator)
            col_rows = conn.execute(
                f"""
                SELECT collection_name, creator,
                       COUNT(*) as cnt,
                       COALESCE(SUM(stl_count), 0) as total_stls,
                       MAX(CASE WHEN cover_thumb IS NOT NULL AND cover_thumb != '' THEN cover_thumb ELSE NULL END) as sample_thumb,
                       MIN(rel_path) as sample_rel_path
                FROM models
                WHERE {' AND '.join(col_where)}
                GROUP BY collection_name, creator
                ORDER BY cnt DESC, collection_name ASC
                LIMIT 12
                """,
                col_params,
            ).fetchall()
            for cr in col_rows:
                cover_url = f"/covers-cache/{cr['sample_thumb']}" if cr["sample_thumb"] else None
                # Prefer a collection-level group image if present in the parent folder on disk
                if config.LIBRARY_DIR.is_dir() and cr["sample_rel_path"]:
                    try:
                        parts = Path(cr["sample_rel_path"]).parts
                        if len(parts) >= 2:
                            col_dir = config.LIBRARY_DIR / parts[0] / parts[1]
                            if col_dir.is_dir():
                                imgs = sorted(
                                    [p for p in col_dir.iterdir() if p.is_file() and p.suffix.lower() in config.IMAGE_EXTENSIONS],
                                    key=lambda p: (0 if p.stem.lower() in {"cover", "all", "group"} else 1, p.name.lower()),
                                )
                                if imgs:
                                    rel_img = str(imgs[0].relative_to(config.LIBRARY_DIR)).replace("\\", "/")
                                    cover_url = f"/api/image?path={quote(rel_img)}"
                    except Exception:
                        pass
                collection_cards.append({
                    "name": cr["collection_name"],
                    "creator": cr["creator"],
                    "count": cr["cnt"],
                    "total_stls": cr["total_stls"],
                    "cover_url": cover_url,
                })

        return {"total": total, "items": items, "collection_cards": collection_cards}
    finally:
        conn.close()


@app.get("/api/models/{model_id:path}")
def get_model_detail(model_id: str) -> dict[str, Any]:
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM models WHERE id = ?", (model_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Modelo no encontrado")
        d = dict(row)
        d["tags"] = json.loads(d.pop("tags_json"))
        d["support_modes"] = json.loads(d.pop("support_modes_json"))
        d["variants"] = json.loads(d.pop("variants_json"))
        d["cover_url"] = f"/covers-cache/{d['cover_thumb']}" if d["cover_thumb"] else None
        d["abs_path"] = str(config.LIBRARY_DIR / d["rel_path"]) if config.LIBRARY_DIR.is_dir() else None
        renders: list[dict[str, str]] = []
        if config.LIBRARY_DIR.is_dir() and d["rel_path"]:
            try:
                unit_dir = safe_resolve_library_path(d["rel_path"])
                if unit_dir.is_dir():
                    from urllib.parse import quote
                    imgs: list[tuple[int, str, Path]] = []
                    for p in unit_dir.rglob("*"):
                        if p.is_file() and p.suffix.lower() in config.IMAGE_EXTENSIONS:
                            rel_from_unit = p.relative_to(unit_dir)
                            is_cover = 0 if (len(rel_from_unit.parts) == 1 and p.stem.lower() == "cover") else (1 if len(rel_from_unit.parts) == 1 else 2)
                            imgs.append((is_cover, str(rel_from_unit).lower(), p))
                    imgs.sort(key=lambda x: (x[0], x[1]))
                    import hashlib
                    seen_img_hashes: set[str] = set()
                    for _, _, p in imgs:
                        try:
                            ih = hashlib.md5(p.read_bytes()).hexdigest()
                        except Exception:
                            continue
                        if ih in seen_img_hashes:
                            continue
                        seen_img_hashes.add(ih)
                        rel_lib = str(p.relative_to(config.LIBRARY_DIR)).replace("\\", "/")
                        rel_unit = p.relative_to(unit_dir)
                        lbl = rel_unit.parent.name if len(rel_unit.parts) > 1 else p.stem
                        renders.append({"url": f"/api/image?path={quote(rel_lib)}", "rel_path": rel_lib, "label": lbl})
                        if len(renders) >= 30:
                            break
            except Exception:
                pass
        d["renders"] = renders
        return d
    finally:
        conn.close()


@app.get("/api/cover-full/{model_id:path}")
def get_full_cover(model_id: str) -> FileResponse:
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT cover_rel_path, cover_thumb FROM models WHERE id = ?",
            (model_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Modelo no encontrado")
        if row["cover_rel_path"] and config.LIBRARY_DIR.is_dir():
            target = safe_resolve_library_path(row["cover_rel_path"])
            if target.is_file():
                return FileResponse(str(target))
        if row["cover_thumb"]:
            thumb = config.COVERS_CACHE_DIR / row["cover_thumb"]
            if thumb.is_file():
                return FileResponse(str(thumb))
        raise HTTPException(status_code=404, detail="Portada no disponible")
    finally:
        conn.close()


@app.get("/api/file3d")
def stream_3d_file(path: str = Query(...)) -> FileResponse:
    target = safe_resolve_library_path(path)
    if not target.is_file() or target.suffix.lower() not in config.MODEL_3D_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Solo se pueden servir archivos .stl, .3mf u .obj")
    return FileResponse(str(target), filename=target.name)


@app.get("/api/image")
def stream_image_file(path: str = Query(...)) -> FileResponse:
    target = safe_resolve_library_path(path)
    if not target.is_file() or target.suffix.lower() not in config.IMAGE_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Solo se pueden servir imágenes")
    return FileResponse(str(target))


def _get_mmf_api_key() -> str:
    key = os.environ.get("MMF_API_KEY", "").strip()
    if key:
        return key
    fetcher = Path(r"C:\Users\David\tools\mmf_fetcher.py")
    if fetcher.is_file():
        import re
        m = re.search(r'API_KEY\s*=\s*"([^"]+)"', fetcher.read_text(encoding="utf-8", errors="ignore"))
        if m:
            return m.group(1)
    return ""


@app.get("/api/mmf/search")
def search_mmf_covers(q: str = Query(..., min_length=2), creator: str = Query("")) -> dict[str, Any]:
    import urllib.request
    import urllib.parse
    api_key = _get_mmf_api_key()
    if not api_key:
        raise HTTPException(status_code=500, detail="No se encontró MMF_API_KEY")

    query = f"{creator} {q}".strip() if creator and creator not in ("Otros Creadores", "General") else q.strip()
    url = "https://www.myminifactory.com/api/v2/search?q=" + urllib.parse.quote(query) + "&per_page=12"
    req = urllib.request.Request(
        url,
        headers={
            "key": api_key,
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 DablaansWarBox/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Error consultando MyMiniFactory: {e}")

    results = []
    for item in data.get("items", []):
        images = item.get("images") or []
        if not images:
            continue
        primary = next((im for im in images if im.get("is_primary")), images[0])
        large_url = (primary.get("large") or {}).get("url") or (primary.get("standard") or {}).get("url") or (primary.get("original") or {}).get("url")
        thumb_url = (primary.get("tiny") or {}).get("url") or (primary.get("thumbnail") or {}).get("url") or large_url
        if not large_url:
            continue
        designer_obj = item.get("designer") or {}
        results.append({
            "name": item.get("name") or "",
            "designer": designer_obj.get("name") or designer_obj.get("username") or "",
            "image_url": large_url,
            "thumb_url": thumb_url,
            "mmf_url": item.get("url") or "",
        })
    return {"query": query, "results": results}


class SetMmfCoverRequest(BaseModel):
    model_id: str
    image_url: str
    target_rel_path: str | None = None
    mode: str = "replace"  # "replace" | "add"


class DeleteImageRequest(BaseModel):
    model_id: str
    rel_path: str


@app.post("/api/images/delete")
def delete_unit_image(req: DeleteImageRequest) -> dict[str, Any]:
    if not config.LIBRARY_DIR.is_dir():
        raise HTTPException(status_code=400, detail="Biblioteca en D: no conectada")
    target_path = safe_resolve_library_path(req.rel_path)
    if not target_path.is_file() or target_path.suffix.lower() not in config.IMAGE_EXTENSIONS:
        raise HTTPException(status_code=404, detail="Imagen no encontrada")

    target_path.unlink()

    conn = get_db()
    try:
        row = conn.execute("SELECT id, rel_path, cover_rel_path FROM models WHERE id = ?", (req.model_id,)).fetchone()
        cleared_main = False
        if row and row["cover_rel_path"]:
            cur_cover = safe_resolve_library_path(row["cover_rel_path"])
            if cur_cover.resolve() == target_path.resolve() or not cur_cover.exists():
                conn.execute(
                    "UPDATE models SET cover_rel_path = NULL, cover_thumb = NULL, cover_hash = NULL, cover_is_shared = 0 WHERE id = ?",
                    (req.model_id,),
                )
                conn.commit()
                cleared_main = True
        return {"status": "ok", "cleared_main": cleared_main}
    finally:
        conn.close()


@app.post("/api/mmf/set-cover")
def set_mmf_cover(req: SetMmfCoverRequest) -> dict[str, Any]:
    import hashlib
    import urllib.request
    import urllib.parse
    from PIL import Image
    from io import BytesIO

    if not config.LIBRARY_DIR.is_dir():
        raise HTTPException(status_code=400, detail="Biblioteca en D: no conectada")

    conn = get_db()
    try:
        row = conn.execute("SELECT id, rel_path, cover_rel_path, cover_thumb FROM models WHERE id = ?", (req.model_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Modelo no encontrado")
        unit_dir = safe_resolve_library_path(row["rel_path"])
        if not unit_dir.is_dir():
            raise HTTPException(status_code=404, detail="Carpeta de unidad no encontrada en disco")

        parts = urllib.parse.urlsplit(req.image_url)
        safe_url = urllib.parse.urlunsplit((
            parts.scheme,
            parts.netloc,
            urllib.parse.quote(urllib.parse.unquote(parts.path), safe="/:@!$&'()*+,;=-._~"),
            parts.query,
            parts.fragment,
        ))
        http_req = urllib.request.Request(safe_url, headers={"User-Agent": "Mozilla/5.0 DablaansWarBox/1.0"})
        with urllib.request.urlopen(http_req, timeout=15) as resp:
            raw = resp.read()
        if len(raw) < 1024:
            raise HTTPException(status_code=400, detail="Imagen descargada inválida")

        is_main_cover = True
        if req.mode == "add":
            import time
            renders_dir = unit_dir / "Renders"
            renders_dir.mkdir(exist_ok=True)
            save_path = renders_dir / f"render_{int(time.time() * 1000)}.jpg"
            is_main_cover = not (unit_dir / "cover.jpg").exists() and not (unit_dir / "cover.png").exists()
            if is_main_cover:
                save_path = unit_dir / "cover.jpg"
        elif not row["cover_rel_path"]:
            # If the model currently has no root cover in DB, replacing always sets unit_dir/cover.jpg
            save_path = unit_dir / "cover.jpg"
            is_main_cover = True
        elif req.target_rel_path:
            target_path = safe_resolve_library_path(req.target_rel_path)
            if not target_path.parent.is_dir():
                raise HTTPException(status_code=404, detail="Carpeta destino no encontrada")
            is_main_cover = (
                target_path.parent.resolve() == unit_dir.resolve()
                and target_path.stem.lower() == "cover"
            )
            save_path = target_path
        else:
            save_path = unit_dir / "cover.jpg"

        with Image.open(BytesIO(raw)) as im:
            rgb = im.convert("RGB")
            fmt = "PNG" if save_path.suffix.lower() == ".png" else "JPEG"
            if fmt == "PNG":
                im.convert("RGBA").save(save_path, "PNG")
            else:
                rgb.save(save_path, "JPEG", quality=92)

            if is_main_cover:
                img_hash = hashlib.md5(save_path.read_bytes()).hexdigest()
                thumb_name = f"{img_hash}.webp"
                thumb_path = config.COVERS_CACHE_DIR / thumb_name
                rgb_thumb = rgb.copy()
                rgb_thumb.thumbnail((420, 420), Image.Resampling.LANCZOS)
                rgb_thumb.save(thumb_path, "WEBP", quality=84)
                rel_cover = str(save_path.relative_to(config.LIBRARY_DIR)).replace("\\", "/")
                conn.execute(
                    "UPDATE models SET cover_rel_path = ?, cover_thumb = ?, cover_hash = ?, cover_is_shared = 0 WHERE id = ?",
                    (rel_cover, thumb_name, img_hash, req.model_id),
                )
                conn.commit()
                return {
                    "status": "ok",
                    "is_main_cover": True,
                    "cover_url": f"/covers-cache/{thumb_name}",
                    "rel_path": rel_cover,
                }

        rel_saved = str(save_path.relative_to(config.LIBRARY_DIR)).replace("\\", "/")
        return {
            "status": "ok",
            "is_main_cover": False,
            "image_url": f"/api/image?path={urllib.parse.quote(rel_saved)}",
            "rel_path": rel_saved,
        }
    finally:
        conn.close()


class OpenFolderRequest(BaseModel):
    rel_path: str


@app.post("/api/open-folder")
def open_folder_in_explorer(req: OpenFolderRequest) -> dict[str, str]:
    target = safe_resolve_library_path(req.rel_path)
    folder = target if target.is_dir() else target.parent
    try:
        os.startfile(str(folder))
    except Exception:
        subprocess.Popen(["explorer.exe", str(folder)])
    return {"status": "opened", "path": str(folder)}


@app.post("/api/reindex")
async def trigger_reindex() -> dict[str, Any]:
    return await asyncio.to_thread(indexer.rebuild_index)


@app.get("/api/queue")
def get_telegram_queue() -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    if config.QUEUE_FILE.is_file():
        try:
            items = json.loads(config.QUEUE_FILE.read_text(encoding="utf-8"))
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Error leyendo cola_descargas.json: {exc}")

    # Inspect descargas/ read-only
    downloaded_files: dict[str, dict[str, Any]] = {}
    active_parts: list[dict[str, Any]] = []
    suspicious_small: list[dict[str, Any]] = []

    if config.DOWNLOADS_DIR.is_dir():
        for entry in sorted(config.DOWNLOADS_DIR.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not entry.is_file():
                continue
            sz_bytes = entry.stat().st_size
            sz_mb = round(sz_bytes / (1024 * 1024), 2)
            info = {
                "name": entry.name,
                "size_mb": sz_mb,
                "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(entry.stat().st_mtime)),
            }
            if entry.name.lower().endswith(".part"):
                active_parts.append(info)
            else:
                downloaded_files[entry.name.lower()] = info
                if sz_bytes < 1024 * 1024 and entry.suffix.lower() in (".rar", ".zip", ".7z"):
                    suspicious_small.append(info)

    status_counts: dict[str, int] = {}
    pending_mb = 0.0
    completed_mb = 0.0
    for it in items:
        st = it.get("status", "DESCONOCIDO")
        status_counts[st] = status_counts.get(st, 0) + 1
        sz = float(it.get("size_mb") or 0)
        if st == "PENDIENTE":
            pending_mb += sz
        elif st == "COMPLETADO":
            completed_mb += sz

        expected_name = (it.get("custom_filename") or it.get("filename") or "").lower()
        it["in_downloads_dir"] = expected_name in downloaded_files if expected_name else False

    return {
        "total": len(items),
        "status_counts": status_counts,
        "pending_gb": round(pending_mb / 1024, 2),
        "completed_gb": round(completed_mb / 1024, 2),
        "active_parts": active_parts,
        "suspicious_small_files": suspicious_small,
        "downloads_count": len(downloaded_files),
        "items": items,
    }


def _disk_info(path_str: str, label: str) -> dict[str, Any]:
    p = Path(path_str)
    if not p.exists():
        return {"label": label, "path": path_str, "online": False}
    try:
        usage = shutil.disk_usage(p)
        total_gb = round(usage.total / (1024 ** 3), 2)
        free_gb = round(usage.free / (1024 ** 3), 2)
        used_gb = round(usage.used / (1024 ** 3), 2)
        pct = round((usage.used / usage.total) * 100, 1) if usage.total else 0.0
        return {
            "label": label,
            "path": path_str,
            "online": True,
            "total_gb": total_gb,
            "used_gb": used_gb,
            "free_gb": free_gb,
            "used_pct": pct,
        }
    except Exception as exc:
        return {"label": label, "path": path_str, "online": False, "error": str(exc)}


@app.get("/api/storage")
def get_storage_status() -> dict[str, Any]:
    disks = [
        _disk_info("C:\\", "SSD Sistema y Descargas (C:)"),
        _disk_info("D:\\", "Almacenamiento Biblioteca 3D (D:)"),
        _disk_info("Z:\\", "Synology NAS Disco 2 (Z:)"),
    ]

    pending_nas: list[dict[str, Any]] = []
    pending_nas_gb = 0.0
    if config.NAS_PENDING_DIR.is_dir():
        for root, _, files in os.walk(config.NAS_PENDING_DIR):
            for f in files:
                fp = Path(root) / f
                try:
                    sz = fp.stat().st_size
                except OSError:
                    sz = 0
                pending_nas_gb += sz / (1024 ** 3)
                pending_nas.append(
                    {"name": fp.relative_to(config.NAS_PENDING_DIR).as_posix(), "size_mb": round(sz / (1024 * 1024), 2)}
                )

    now = time.time()
    nas_folders: list[dict[str, Any]] = []
    nas_online = config.NAS_BACKUP_DIR.is_dir()
    if nas_online:
        if _nas_cache["data"] and (now - _nas_cache["ts"] < 60):
            nas_folders = _nas_cache["data"]
        else:
            try:
                for sub in sorted(config.NAS_BACKUP_DIR.iterdir()):
                    if not sub.is_dir():
                        continue
                    cnt = 0
                    total_b = 0
                    for r, _, fs in os.walk(sub):
                        cnt += len(fs)
                        for fn in fs:
                            try:
                                total_b += (Path(r) / fn).stat().st_size
                            except OSError:
                                pass
                    nas_folders.append(
                        {"name": sub.name, "file_count": cnt, "total_gb": round(total_b / (1024 ** 3), 2)}
                    )
                _nas_cache["ts"] = now
                _nas_cache["data"] = nas_folders
            except Exception:
                pass
    else:
        # Fallback to latest NAS audit JSON if Z: is asleep/disconnected
        for audit_file in config.NAS_AUDIT_FILES:
            if audit_file.is_file():
                try:
                    raw = json.loads(audit_file.read_text(encoding="utf-8"))
                    d2 = (
                        raw.get("Disco_2_Backups_Comprimidos")
                        or raw.get("Disco_2_Backups_RARS")
                        or raw.get("backup_disco_2")
                        or {}
                    )
                    for k, v in d2.items():
                        if isinstance(v, dict):
                            nas_folders.append(
                                {
                                    "name": k,
                                    "file_count": v.get("count", 0),
                                    "total_gb": v.get("total_gb", 0),
                                    "from_cached_audit": True,
                                }
                            )
                    break
                except Exception:
                    pass

    return {
        "disks": disks,
        "nas_online": nas_online,
        "nas_folders": nas_folders,
        "pending_nas_count": len(pending_nas),
        "pending_nas_gb": round(pending_nas_gb, 2),
        "pending_nas_items": pending_nas[:100],
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
