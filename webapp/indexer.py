"""Read-only indexer that builds the portable SQLite catalog and WebP cover cache."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

from PIL import Image

import config

# Ensure sibling/parent tools aren't mutated; read-only helpers only.
VARIANT_DIR_NAMES = {
    "stl", "stls", "supported", "unsupported", "presupported", "pre-supported",
    "no support", "no supports", "non-supported", "supported stl", "unsupported stl",
    "ps", "us", "lychee", "chitubox", "lys", "files", "model", "models", "default",
    "base", "bases", "render", "renders", "0render", "image", "images", "img",
    "28mm", "32mm", "75mm", "28mm supported", "28mm unsupported",
    "32mm supported", "32mm unsupported", "fdm", "adv fdm", "resin",
    "resin supported", "supportless", "combined", "pack", "bits", "parts",
    "thin supports", "heavy supports", "medium supports", "supports",
    "arms", "arm", "chest", "chests", "hands", "hand", "heads", "head",
    "legs", "leg", "torsos", "torso", "weapons", "weapon", "shields", "shield",
    "bodies", "body", "banners", "banner", "capes", "cape", "backpacks", "mounts",
    "accessories", "props", "tails", "wings", "helmets", "shoulder pads", "shoulders",
    "core", "extras", "options", "alternative", "alt", "modular", "v1", "v2",
    "stl 3d files", "stl files",
    "branches", "tree", "whole",
}
VARIANT_DIR_REGEX = re.compile(
    r"^(kit\s*[0-9ivx]+\b.*|pose\s*[0-9]+\b.*|v[0-9]+\b.*|part\s*[0-9]+\b.*|set\s*[0-9]+\b.*|.*\((no saddle|no helmet)\).*|.*saddleless.*|standalone\s+(?:beast|goldhorn|nightmauler|wild\s+horse).*|(?:alternate|alternative)\s+version.*|extra\s*parts.*|empty\s+.*hands?.*|no\s+string\s+bow.*|no\s+wings\s+body.*|mounted\s+warchief\s+girroz)$",
    re.IGNORECASE,
)

CREATOR_NAMES = {
    "reglamentos y manuales pdf": "Reglamentos y Manuales",
    "tired world studio": "Tired World Studio",
    "arbiter miniatures": "Arbiter Miniatures",
    "one page rules": "One Page Rules - Fantasy",
    "one page rules - fantasy": "One Page Rules - Fantasy",
    "one page rules - grimdark future": "One Page Rules - Grimdark Future",
    "star wars x-wing": "Star Wars X-Wing",
    "titan forge miniatures": "Titan Forge Miniatures",
    "lost kingdom miniatures": "Lost Kingdom Miniatures",
    "highlands miniatures": "Highlands Miniatures",
    "vae victis miniatures": "Vae Victis Miniatures",
    "dragon trappers lodge": "Dragon Trappers Lodge",
    "artisan guild": "Artisan Guild",
    "warhammer y mordheim": "Warhammer & Mordheim",
    "otros creadores": "Otros Creadores",
    "fleshcraft studio": "Fleshcraft Studio",
    "avatars of war": "Avatars of War",
    "monstrous encounters": "Monstrous Encounters",
    "dungeon classics phandalin": "Dungeon Classics",
    "duncan shadow": "Duncan Shadow",
    "crippled god foundry": "Crippled God Foundry",
}


def resolve_creator_name(top_folder: str) -> str:
    key = re.sub(r"^\d{2}_", "", top_folder).replace("_", " ").strip().lower()
    return CREATOR_NAMES.get(key, clean_display_name(top_folder))


def is_variant_dir(name: str) -> bool:
    norm = name.lower().replace("_", " ").strip()
    return norm in VARIANT_DIR_NAMES or bool(VARIANT_DIR_REGEX.match(norm))


def clean_display_name(raw_name: str) -> str:
    name = raw_name.replace("_", " ").strip()
    name = re.sub(r"^(Arbiter\s*-\s*\d{4}-\d{2}\s*:\s*)", "", name, flags=re.I)
    name = re.sub(r"^(Dragon\s+Trapper'?s?\s+Lodge\s*[-_]\s*)", "", name, flags=re.I)
    name = re.sub(r"^(VVM\s+[A-Z]+\s+\d{2}\s+)", "", name, flags=re.I)
    name = re.sub(r"^(Avatars\s+of\s+War\s+)", "", name, flags=re.I)
    name = re.sub(r"^Artisan\s+Guild\s*(?:-\s*\d{4,6}\s*-\s*[^-]+-\s*|-\s*)", "", name, flags=re.I)
    name = re.sub(r"^(MU|DMW|AoFQ|OPR)\s*-\s*", "", name, flags=re.I)
    name = re.sub(r"\s+By\s+(Highlands\s+Miniatures|AiR)\s*$", "", name, flags=re.I)
    name = re.sub(r"\s*DuncanShadow\s*$", "", name, flags=re.I)
    name = re.sub(r"\s*\(\d{2}\.\d{2}\.\d{2}\)\s*$", "", name)
    name = re.sub(r"\s*[-_]\s*(Supported|Unsupported|Presupported)\s*$", "", name, flags=re.I)
    for pref in (
        "OnePageRules - ", "One Page Rules - ", "OPR - ",
        "Lost Kingdom - ", "Titan Forge - ", "Highlands Miniatures - ",
        "Highlands Miniatures ", "UNSUPPORTED ", "PRESUPPORTED ",
    ):
        if name.lower().startswith(pref.lower()):
            name = name[len(pref):]
    name = re.sub(
        r"[\s_-]*(PlanetSTL|@tridrob|t\.me[_\w]*|\(PS\)|\(US\))",
        "",
        name,
        flags=re.IGNORECASE,
    )
    name = re.sub(r"\s{2,}", " ", name).strip(" -_")
    if name.isupper() and len(name) > 4:
        name = name.title()
    return name or raw_name


def detect_support_modes(rel_path: str, file_paths: list[str]) -> list[str]:
    joined = (rel_path + " " + " ".join(file_paths)).lower()
    modes: list[str] = []
    if any(k in joined for k in ("supportless", "support-free", "support free", "01_tired_world_studio")):
        modes.append("Supportless")
    if any(k in joined for k in ("adv fdm", "adv_fdm", "/fdm/", "\\fdm\\", " fdm")):
        modes.append("FDM")
    has_pre = any(k in joined for k in ("presupported", "pre-supported", "/supported", "\\supported"))
    if has_pre:
        modes.append("Presupported")
    has_un = any(k in joined for k in ("unsupported", "non-supported", "no support", "no_support"))
    if has_un or not modes:
        modes.append("Unsupported")
    return modes


def md5_file(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_cover_thumb(cover_path: Path | None) -> tuple[str | None, str | None]:
    """Generate a compact 420px WebP thumbnail in data/covers/ keyed by image MD5."""
    if not cover_path or not cover_path.is_file():
        return None, None
    try:
        digest = md5_file(cover_path)
        thumb_name = f"{digest}.webp"
        thumb_path = config.COVERS_CACHE_DIR / thumb_name
        if not thumb_path.exists():
            config.COVERS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
            with Image.open(cover_path) as img:
                if img.mode not in ("RGB", "RGBA"):
                    img = img.convert("RGB")
                img.thumbnail((420, 420), Image.Resampling.LANCZOS)
                img.save(thumb_path, format="WEBP", quality=82, method=4)
        return thumb_name, digest
    except Exception:
        return None, None


def find_best_cover(folder: Path) -> Path | None:
    """Locate the best cover image inside a folder (root first, then shallow renders)."""
    if not folder.is_dir():
        return None
    for name in config.COVER_FILENAMES:
        cand = folder / name
        if cand.is_file():
            return cand

    # Check direct images or 1-level render folders, skipping promo/patreon/logo junk
    BAD_IMG_WORDS = ("patreon", "join", "discord", "subscribe", "planetstl", "t.me_", "logo", "banner", "terms", "license")
    candidates: list[Path] = []
    try:
        for entry in sorted(folder.iterdir()):
            if entry.is_file() and entry.suffix.lower() in config.IMAGE_EXTENSIONS and not entry.name.startswith("."):
                if not any(w in entry.name.lower() for w in BAD_IMG_WORDS):
                    candidates.append(entry)
            elif entry.is_dir() and entry.name.lower() in ("0render", "render", "renders", "images", "square"):
                for sub in sorted(entry.iterdir()):
                    if sub.is_file() and sub.suffix.lower() in config.IMAGE_EXTENSIONS and not sub.name.startswith("."):
                        if not any(w in sub.name.lower() for w in BAD_IMG_WORDS):
                            candidates.append(sub)
    except PermissionError:
        pass

    if not candidates:
        return None

    for c in candidates:
        low = c.name.lower()
        if any(k in low for k in ("cover", "0sq", "render", "promo", "preview", "card", "box", "thumb")):
            return c
    return candidates[0]


def collect_folder_files(root_folder: Path) -> tuple[list[dict[str, Any]], int, int, float, bool]:
    """Group all 3D files inside a model folder by relative subfolder variant."""
    groups: dict[str, list[dict[str, Any]]] = {}
    stl_count = 0
    total_files = 0
    total_bytes = 0
    has_3mf = False

    for cur_root, dirs, files in os.walk(root_folder):
        dirs[:] = sorted(d for d in dirs if d.upper() != "__MACOSX" and not d.startswith("."))
        cur_path = Path(cur_root)
        rel_sub = cur_path.relative_to(root_folder).as_posix()
        group_label = "Principal" if rel_sub == "." else rel_sub

        for fname in sorted(files):
            if fname.startswith("."):
                continue
            fpath = cur_path / fname
            ext = fpath.suffix.lower()
            if ext not in config.MODEL_3D_EXTENSIONS:
                continue
            try:
                sz = fpath.stat().st_size
            except OSError:
                sz = 0
            rel_to_lib = fpath.relative_to(config.LIBRARY_DIR).as_posix()
            stl_count += 1
            total_files += 1
            total_bytes += sz
            if ext == ".3mf":
                has_3mf = True
            groups.setdefault(group_label, []).append(
                {
                    "name": fname,
                    "ext": ext,
                    "size_mb": round(sz / (1024 * 1024), 2),
                    "rel_path": rel_to_lib,
                }
            )

    variants = [
        {"group": grp, "files": flist}
        for grp, flist in groups.items()
    ]
    return variants, stl_count, total_files, round(total_bytes / (1024 * 1024), 2), has_3mf


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        DROP TABLE IF EXISTS models;
        DROP TABLE IF EXISTS collections;
        DROP TABLE IF EXISTS meta;

        CREATE TABLE meta (
            key TEXT PRIMARY KEY,
            value TEXT
        );

        CREATE TABLE collections (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            parent_id TEXT,
            color TEXT
        );

        CREATE TABLE models (
            id TEXT PRIMARY KEY,
            view_mode TEXT NOT NULL,
            orynt_id TEXT,
            name TEXT NOT NULL,
            creator TEXT NOT NULL,
            collection_id TEXT,
            collection_name TEXT,
            faction TEXT,
            troop_type TEXT,
            rel_path TEXT NOT NULL,
            cover_rel_path TEXT,
            cover_thumb TEXT,
            cover_hash TEXT,
            cover_is_shared INTEGER DEFAULT 0,
            tags_json TEXT NOT NULL,
            support_modes_json TEXT NOT NULL,
            has_3mf INTEGER DEFAULT 0,
            stl_count INTEGER DEFAULT 0,
            total_files INTEGER DEFAULT 0,
            total_size_mb REAL DEFAULT 0,
            variants_json TEXT NOT NULL,
            notes TEXT DEFAULT ''
        );

        CREATE INDEX idx_models_view ON models(view_mode);
        CREATE INDEX idx_models_creator ON models(view_mode, creator);
        CREATE INDEX idx_models_collection ON models(view_mode, collection_id);
        """
    )


def load_collections() -> dict[str, dict[str, Any]]:
    cols: dict[str, dict[str, Any]] = {}
    if not config.ORYNT_COLLECTIONS_PATH.is_file():
        return cols
    with config.ORYNT_COLLECTIONS_PATH.open("r", encoding="utf-8") as fp:
        for line in fp:
            line = line.strip()
            if not line:
                continue
            try:
                c = json.loads(line)
                cols[c["_id"]] = c
            except Exception:
                continue
    return cols


def index_orynt_view(
    conn: sqlite3.Connection,
    collections: dict[str, dict[str, Any]],
) -> int:
    if not config.ORYNT_CACHE_PATH.is_file():
        return 0

    rows: list[tuple[Any, ...]] = []
    cover_hashes: Counter[str] = Counter()
    temp_records: list[dict[str, Any]] = []

    with config.ORYNT_CACHE_PATH.open("r", encoding="utf-8") as fp:
        for line in fp:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except Exception:
                continue

            orynt_id = entry.get("_id", "")
            rel_path = entry.get("source", {}).get("path", "").strip("/")
            if not rel_path:
                continue
            folder = config.LIBRARY_DIR / rel_path
            userdata = entry.get("userdata", {}) or {}
            name = userdata.get("name") or entry.get("sourcedata", {}).get("name") or Path(rel_path).name
            tags = userdata.get("tags") or []
            col_ids = userdata.get("collections") or []
            col_id = col_ids[0] if col_ids else ""
            col_name = collections.get(col_id, {}).get("name", col_id)
            notes = userdata.get("notes") or ""

            attrs = {a.get("key"): a.get("value") for a in (userdata.get("attributes") or [])}
            top_folder = rel_path.split("/")[0]
            creator = attrs.get("creator") or resolve_creator_name(top_folder)
            faction = attrs.get("faction") or col_name or ""
            troop_type = attrs.get("type") or "Infantry"

            if folder.is_dir():
                variants, stl_count, total_files, total_mb, has_3mf = collect_folder_files(folder)
                cover_file = find_best_cover(folder)
            else:
                variants, stl_count, total_files, total_mb, has_3mf = [], 0, 0, 0.0, False
                cover_file = None

            cover_rel = cover_file.relative_to(config.LIBRARY_DIR).as_posix() if cover_file else None
            thumb_name, chash = ensure_cover_thumb(cover_file)
            if chash:
                cover_hashes[chash] += 1

            all_file_rels = [f["rel_path"] for g in variants for f in g["files"]]
            support_modes = detect_support_modes(rel_path, all_file_rels)

            temp_records.append(
                {
                    "id": f"orynt::{orynt_id or rel_path}",
                    "view_mode": "orynt",
                    "orynt_id": orynt_id,
                    "name": name,
                    "creator": creator,
                    "collection_id": col_id,
                    "collection_name": col_name,
                    "faction": faction,
                    "troop_type": troop_type,
                    "rel_path": rel_path,
                    "cover_rel_path": cover_rel,
                    "cover_thumb": thumb_name,
                    "cover_hash": chash,
                    "tags_json": json.dumps(tags, ensure_ascii=False),
                    "support_modes_json": json.dumps(support_modes, ensure_ascii=False),
                    "has_3mf": 1 if has_3mf else 0,
                    "stl_count": stl_count,
                    "total_files": total_files,
                    "total_size_mb": total_mb,
                    "variants_json": json.dumps(variants, ensure_ascii=False),
                    "notes": notes,
                }
            )

    for rec in temp_records:
        chash = rec["cover_hash"]
        is_shared = 1 if (chash and cover_hashes[chash] > 1) else 0
        rows.append(
            (
                rec["id"], rec["view_mode"], rec["orynt_id"], rec["name"],
                rec["creator"], rec["collection_id"], rec["collection_name"],
                rec["faction"], rec["troop_type"], rec["rel_path"],
                rec["cover_rel_path"], rec["cover_thumb"], chash, is_shared,
                rec["tags_json"], rec["support_modes_json"], rec["has_3mf"],
                rec["stl_count"], rec["total_files"], rec["total_size_mb"],
                rec["variants_json"], rec["notes"],
            )
        )

    conn.executemany(
        """
        INSERT INTO models VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
        )
        """,
        rows,
    )
    return len(rows)


def discover_smart_units(library_dir: Path) -> list[Path]:
    """
    Walk D:\\Biblioteca_3D and identify logical 3D unit folders:
    - Folds variant/support/scale/modular-part folders (Arms, Chest, Supported, FDM, Bases...)
      up into their parent unit card.
    - Unfolds mega-packs and Kickstarter campaigns into individual unit cards when child folders
      are distinct unit names containing 3D models.
    """
    # Precompute which directories have any 3D files anywhere below them
    has_3d_subtree: dict[Path, bool] = {}
    has_3d_direct: dict[Path, bool] = {}

    for cur_root, dirs, files in os.walk(library_dir, topdown=False):
        cur = Path(cur_root)
        dirs[:] = [d for d in dirs if d.upper() != "__MACOSX" and not d.startswith(".")]
        direct = any(Path(f).suffix.lower() in config.MODEL_3D_EXTENSIONS for f in files if not f.startswith("."))
        has_3d_direct[cur] = direct
        sub = direct or any(has_3d_subtree.get(cur / d, False) for d in dirs)
        has_3d_subtree[cur] = sub

    units: list[Path] = []

    def walk_smart(folder: Path, depth: int) -> None:
        if not has_3d_subtree.get(folder, False):
            return

        try:
            subdirs = sorted(
                d for d in folder.iterdir()
                if d.is_dir() and d.name.upper() != "__MACOSX" and not d.name.startswith(".")
                and has_3d_subtree.get(d, False)
            )
        except PermissionError:
            subdirs = []

        # Never treat the library root or top-level <XX_Studio> folder as a single unit
        if depth <= 1:
            if depth == 1 and has_3d_direct.get(folder, False) and not subdirs:
                units.append(folder)
            else:
                for sd in subdirs:
                    walk_smart(sd, depth + 1)
            return

        # Keep each RC plane folder under Aviones_RC as one atomic model card
        if folder.parent.name.lower() == "aviones_rc":
            units.append(folder)
            return

        # Studios whose folder/unit structure matches Orynt3D's exact true-model depth
        rel_parts = folder.relative_to(library_dir).parts
        studio_key = re.sub(r"^\d{2}_", "", rel_parts[0]).replace("_", " ").strip().lower()
        if studio_key == "warhammer y mordheim" and len(rel_parts) == 2:
            units.append(folder)
            return
        if studio_key == "crippled god foundry" and len(rel_parts) == 3:
            units.append(folder)
            return
        if studio_key == "tired world studio" and len(rel_parts) == 3:
            units.append(folder)
            return
        if studio_key == "dungeon classics phandalin" and len(rel_parts) == 2:
            units.append(folder)
            return
        if studio_key == "vae victis miniatures":
            if len(rel_parts) == 2 and rel_parts[1].lower() in {"sword for hire humans vol 01", "corrupted circus"}:
                units.append(folder)
                return
            if len(rel_parts) == 3:
                units.append(folder)
                return
        if studio_key == "highlands miniatures":
            if rel_parts[1].lower() in {"dwarfs_sons_of_ymir", "sewer_vermin_mastery_2025_06"}:
                if len(rel_parts) == 3:
                    units.append(folder)
                    return
            elif len(rel_parts) == 2:
                units.append(folder)
                return
        if studio_key == "arbiter miniatures":
            if rel_parts[1].lower() == "monthly_releases":
                if len(rel_parts) == 3:
                    units.append(folder)
                    return
            elif len(rel_parts) == 2:
                units.append(folder)
                return
        if studio_key in ("one page rules", "one page rules - fantasy", "one page rules - grimdark future", "star wars x-wing") and len(rel_parts) == 3:
            units.append(folder)
            return
        if len(rel_parts) == 3 and rel_parts[2].lower() in {"bases", "escenografia"}:
            units.append(folder)
            return
        if studio_key == "monstrous encounters":
            if len(rel_parts) == 2 and rel_parts[1].lower() == "orc warriors":
                units.append(folder)
                return
            if len(rel_parts) == 3 and rel_parts[1].lower().startswith("starter army"):
                units.append(folder)
                return

        non_variant_children = [sd for sd in subdirs if not is_variant_dir(sd.name)]
        # Special wrapper case: a folder whose sole purpose is wrapping one inner folder with same/variant name
        if non_variant_children:
            # Recurse into child units; if this parent also holds direct 3D files not inside children, include it if meaningful
            if has_3d_direct.get(folder, False) and len(non_variant_children) == 1 and non_variant_children[0].name.lower() == folder.name.lower():
                units.append(folder)
                return
            STANDALONE_VARIANT_CARDS = {"bases", "escenografia", "scenery", "terrain", "bases and terrain", "busts", "weapon racks"}
            for sd in subdirs:
                if is_variant_dir(sd.name):
                    if sd.name.lower().replace("_", " ").strip() in STANDALONE_VARIANT_CARDS:
                        units.append(sd)
                else:
                    walk_smart(sd, depth + 1)
        else:
            # All 3D children (if any) are variants/supports/modular body parts -> this folder IS the unit!
            units.append(folder)

    walk_smart(library_dir, 0)
    return units


def index_smart_view(
    conn: sqlite3.Connection,
    orynt_by_path: dict[str, dict[str, Any]],
    collections: dict[str, dict[str, Any]],
) -> int:
    if not config.LIBRARY_DIR.is_dir():
        return 0

    unit_folders = discover_smart_units(config.LIBRARY_DIR)
    cover_hashes: Counter[str] = Counter()
    temp_records: list[dict[str, Any]] = []

    for folder in unit_folders:
        rel_path = folder.relative_to(config.LIBRARY_DIR).as_posix()
        parts = rel_path.split("/")
        top_folder = parts[0]
        creator = resolve_creator_name(top_folder)

        # Inherit Orynt3D metadata if this folder or a parent exists in Orynt cache
        orynt_match = None
        probe = rel_path
        while probe:
            if probe.lower() in orynt_by_path:
                orynt_match = orynt_by_path[probe.lower()]
                break
            if "/" not in probe:
                break
            probe = probe.rsplit("/", 1)[0]

        col_id = ""
        col_name = ""
        faction = ""
        troop_type = "Infantry"
        tags: list[str] = []

        if orynt_match:
            if creator == "Otros Creadores" and orynt_match.get("creator"):
                creator = orynt_match["creator"]
            col_id = orynt_match.get("collection_id", "")
            col_name = orynt_match.get("collection_name", "")
            faction = orynt_match.get("faction", "")
            troop_type = orynt_match.get("troop_type", "Infantry")
            tags = json.loads(orynt_match.get("tags_json", "[]"))
        elif len(parts) >= 2:
            col_name = clean_display_name(parts[1])
            faction = col_name

        if not col_name and len(parts) >= 2:
            col_name = clean_display_name(parts[1])

        col_norm = {
            "saurians (fantasy)": "Saurians Fantasy",
            "saurian starhost (scifi)": "Saurian StarHost SciFi",
        }
        if col_name:
            col_name = col_norm.get(col_name.lower().strip(), col_name)

        # Clean unit title; avoid inheriting studio-prefixed or truncated Orynt3D names
        display_name = clean_display_name(folder.name)
        if orynt_match and orynt_match["rel_path"].lower() == rel_path.lower():
            orynt_clean = clean_display_name(orynt_match["name"] or "")
            if orynt_clean and len(orynt_clean) > len(display_name) and not any(x in (orynt_match["name"] or "").lower() for x in ["arbiter -", "highlands", "dragon trapper", "vvm ", "avatars of war"]):
                display_name = orynt_clean

        variants, stl_count, total_files, total_mb, has_3mf = collect_folder_files(folder)
        if stl_count == 0:
            continue

        cover_file = find_best_cover(folder)
        cover_rel = cover_file.relative_to(config.LIBRARY_DIR).as_posix() if cover_file else None
        thumb_name, chash = ensure_cover_thumb(cover_file)
        if chash:
            cover_hashes[chash] += 1

        all_file_rels = [f["rel_path"] for g in variants for f in g["files"]]
        support_modes = detect_support_modes(rel_path, all_file_rels)

        # Refine tags for support modes
        tag_set = set(tags)
        for sm in support_modes:
            tag_set.add(sm.lower())

        temp_records.append(
            {
                "id": f"smart::{rel_path}",
                "view_mode": "smart",
                "orynt_id": orynt_match["orynt_id"] if orynt_match and orynt_match["rel_path"].lower() == rel_path.lower() else None,
                "name": display_name,
                "creator": creator,
                "collection_id": col_id,
                "collection_name": col_name,
                "faction": faction,
                "troop_type": troop_type,
                "rel_path": rel_path,
                "cover_rel_path": cover_rel,
                "cover_thumb": thumb_name,
                "cover_hash": chash,
                "tags_json": json.dumps(sorted(tag_set), ensure_ascii=False),
                "support_modes_json": json.dumps(support_modes, ensure_ascii=False),
                "has_3mf": 1 if has_3mf else 0,
                "stl_count": stl_count,
                "total_files": total_files,
                "total_size_mb": total_mb,
                "variants_json": json.dumps(variants, ensure_ascii=False),
                "notes": orynt_match.get("notes", "") if orynt_match and orynt_match["rel_path"].lower() == rel_path.lower() else "",
            }
        )

    rows: list[tuple[Any, ...]] = []
    for rec in temp_records:
        chash = rec["cover_hash"]
        is_shared = 1 if (chash and cover_hashes[chash] > 1) else 0
        rows.append(
            (
                rec["id"], rec["view_mode"], rec["orynt_id"], rec["name"],
                rec["creator"], rec["collection_id"], rec["collection_name"],
                rec["faction"], rec["troop_type"], rec["rel_path"],
                rec["cover_rel_path"], rec["cover_thumb"], chash, is_shared,
                rec["tags_json"], rec["support_modes_json"], rec["has_3mf"],
                rec["stl_count"], rec["total_files"], rec["total_size_mb"],
                rec["variants_json"], rec["notes"],
            )
        )

    conn.executemany(
        """
        INSERT INTO models VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
        )
        """,
        rows,
    )
    return len(rows)


def rebuild_index() -> dict[str, Any]:
    start = time.time()
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.COVERS_CACHE_DIR.mkdir(parents=True, exist_ok=True)

    tmp_db = config.DB_PATH.with_suffix(".db.tmp")
    if tmp_db.exists():
        tmp_db.unlink()

    collections = load_collections()
    conn = sqlite3.connect(tmp_db)
    try:
        init_db(conn)
        conn.executemany(
            "INSERT INTO collections VALUES (?, ?, ?, ?)",
            [
                (cid, c.get("name", cid), c.get("parent"), c.get("color", "#64748b"))
                for cid, c in collections.items()
            ],
        )

        orynt_count = index_orynt_view(conn, collections)
        conn.row_factory = sqlite3.Row
        orynt_rows = conn.execute("SELECT * FROM models WHERE view_mode = 'orynt'").fetchall()
        orynt_by_path = {r["rel_path"].lower(): dict(r) for r in orynt_rows}

        smart_count = index_smart_view(conn, orynt_by_path, collections)

        elapsed = round(time.time() - start, 2)
        conn.executemany(
            "INSERT INTO meta VALUES (?, ?)",
            [
                ("indexed_at", time.strftime("%Y-%m-%d %H:%M:%S")),
                ("orynt_count", str(orynt_count)),
                ("smart_count", str(smart_count)),
                ("elapsed_sec", str(elapsed)),
            ],
        )
        conn.commit()
    finally:
        conn.close()

    os.replace(tmp_db, config.DB_PATH)
    return {
        "orynt_count": orynt_count,
        "smart_count": smart_count,
        "collections_count": len(collections),
        "elapsed_sec": elapsed,
        "db_path": str(config.DB_PATH),
    }


if __name__ == "__main__":
    summary = rebuild_index()
    print(json.dumps(summary, indent=2, ensure_ascii=False))
