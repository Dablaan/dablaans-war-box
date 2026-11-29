r"""
Motor único de ingesta para Dablaan's War Box (Estándar Dablaan).
- Agrupa archivos multi-parte (.part1.rar, .7z.001, .zip.001, .z01/.zip) y detecta paquetes incompletos.
- Extrae en staging sobre D:\_staging_ingest\ (nunca llena C:\).
- Limpia publicidad/basura, aplana envoltorios, unifica Supported/Unsupported, quita prefijos STL_,
  agrupa Bases/Escenografia por colección y deduplica MD5 contra D:\Biblioteca_3D.
- Registra cada operación en SQLite (ingest_jobs) y soporta --dry-run por seguridad.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT_DIR / "config" / "studios.json"
DB_PATH = Path(__file__).resolve().parent / "data" / "library.db"


def load_config() -> dict[str, Any]:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def ensure_ingest_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS ingest_jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            package_name TEXT NOT NULL,
            studio TEXT,
            collection_name TEXT,
            status TEXT NOT NULL,
            files_count INTEGER DEFAULT 0,
            stls_imported INTEGER DEFAULT 0,
            dups_skipped INTEGER DEFAULT 0,
            message TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        )
        """
    )
    conn.commit()


def detect_studio(name: str, cfg: dict[str, Any]) -> str:
    low = name.lower().replace("_", " ")
    for st in cfg.get("studios", []):
        for alias in st.get("aliases", []):
            if alias.lower() in low:
                return st["folder"]
    return "Otros Creadores"


def clean_collection_name(pkg_name: str, studio: str, cfg: dict[str, Any]) -> str:
    s = pkg_name.replace("_", " ").strip()
    # Strip multi-part & archive suffixes
    s = re.sub(r"(\.part\d+|\.7z\.\d+|\.zip\.\d+|\.z\d+)?\.(rar|zip|7z)$", "", s, flags=re.I)
    s = re.sub(r"\.(7z|zip)\.\d+$", "", s, flags=re.I)
    # Strip aliases of detected studio
    for st in cfg.get("studios", []):
        if st["folder"] == studio:
            for alias in sorted(st.get("aliases", []), key=len, reverse=True):
                s = re.sub(rf"\b{re.escape(alias)}\b", "", s, flags=re.I)
    # Strip dates, tags, uploaders
    s = re.sub(r"[\s_-]*(PlanetSTL|@stl_zone|@tridrob|t\.me[_\w]*|\(PS\)|\(US\)|- PS|- Supported|- Unsupported)", "", s, flags=re.I)
    s = re.sub(r"\b20\d{2}[-_.]?\d{2}\b", "", s)
    s = re.sub(r"\b\d{2}\.\d{2}\.\d{2,4}\b", "", s)
    s = re.sub(r"^\d{2}\s+", "", s)
    s = re.sub(r"\s+", " ", s).strip(" -_.")
    return s or pkg_name


def group_download_packages(downloads_dir: Path) -> list[dict[str, Any]]:
    if not downloads_dir.is_dir():
        return []
    entries = sorted(
        [p for p in downloads_dir.iterdir() if p.is_file() and not p.name.startswith("_")],
        key=lambda p: p.name.lower(),
    )
    archive_exts = (".zip", ".rar", ".7z")
    groups: dict[str, dict[str, Any]] = {}

    for p in entries:
        fl = p.name.lower()
        # Skip non-archives (e.g. .tmp, .crdownload)
        is_part_num = bool(re.search(r"\.(7z|zip|rar)\.\d{3}$", fl))
        is_z_part = bool(re.search(r"\.z\d{2}$", fl))
        if not (fl.endswith(archive_exts) or is_part_num or is_z_part):
            continue

        # Normalize group base key
        base = re.sub(r"(\.part\d+)?\.(rar|zip|7z)$", "", p.name, flags=re.I)
        base = re.sub(r"\.(7z|zip|rar)\.\d{3}$", "", base, flags=re.I)
        base = re.sub(r"\.z\d{2}$", "", base, flags=re.I)
        key = base.lower().strip()

        if key not in groups:
            groups[key] = {"base": base, "files": [], "entry_file": None, "complete": True, "reason": ""}
        groups[key]["files"].append(p)

    # Determine entry archive and completeness
    result = []
    for key, g in sorted(groups.items(), key=lambda kv: kv[0]):
        files = g["files"]
        names_low = [f.name.lower() for f in files]
        total_mb = round(sum(f.stat().st_size for f in files) / (1024 * 1024), 1)

        # Case 1: .partN.rar or .partN.zip
        part_nums = []
        for fn in names_low:
            m = re.search(r"\.part(\d+)\.(rar|zip)$", fn)
            if m:
                part_nums.append(int(m.group(1)))
        if part_nums:
            if 1 not in part_nums:
                g["complete"] = False
                g["reason"] = f"Falta part1 (presentes: {sorted(part_nums)})"
            else:
                g["entry_file"] = next(f for f in files if re.search(r"\.part0*1\.(rar|zip)$", f.name.lower()))
                expected = set(range(1, max(part_nums) + 1))
                if set(part_nums) != expected:
                    g["complete"] = False
                    g["reason"] = f"Faltan partes: {sorted(expected - set(part_nums))}"
        # Case 2: .7z.001 / .zip.001
        elif any(re.search(r"\.\d{3}$", fn) for fn in names_low):
            nums = [int(fn.rsplit(".", 1)[1]) for fn in names_low if re.search(r"\.\d{3}$", fn)]
            if 1 not in nums:
                g["complete"] = False
                g["reason"] = f"Falta .001 (presentes: {sorted(nums)})"
            else:
                g["entry_file"] = next(f for f in files if f.name.lower().endswith(".001"))
                expected = set(range(1, max(nums) + 1))
                if set(nums) != expected:
                    g["complete"] = False
                    g["reason"] = f"Faltan partes: {sorted(expected - set(nums))}"
        # Case 3: .z01 + .zip
        elif any(re.search(r"\.z\d{2}$", fn) for fn in names_low):
            zip_main = [f for f in files if f.name.lower().endswith(".zip")]
            if not zip_main:
                g["complete"] = False
                g["reason"] = "Falta archivo .zip principal para conjunto .z01"
            else:
                g["entry_file"] = zip_main[0]
        else:
            g["entry_file"] = files[0]

        g["total_mb"] = total_mb
        result.append(g)
    return result


def extract_recursive(entry_archive: Path, out_dir: Path, p7z: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(p7z), "x", "-y", f"-o{out_dir}", str(entry_archive)], check=True, stdout=subprocess.DEVNULL)
    # Unpack nested archives up to 2 levels
    for _ in range(2):
        nested = [p for p in out_dir.rglob("*") if p.is_file() and p.suffix.lower() in {".zip", ".rar", ".7z"}]
        if not nested:
            break
        for arc in nested:
            sub_out = arc.parent if arc.stem.lower() == arc.parent.name.lower() else (arc.parent / arc.stem)
            sub_out.mkdir(parents=True, exist_ok=True)
            subprocess.run([str(p7z), "x", "-y", f"-o{sub_out}", str(arc)], check=False, stdout=subprocess.DEVNULL)
            arc.unlink(missing_ok=True)


def apply_estandar_dablaan(stage_dir: Path, studio_lib_dir: Path, cfg: dict[str, Any]) -> tuple[int, int]:
    junk_exts = set(cfg.get("junk_extensions", [])) | set(cfg.get("slicer_junk_extensions", []))
    junk_kws = [k.lower() for k in cfg.get("junk_keywords", [])]
    variant_dirs = set(cfg.get("variant_dirs", []))

    # 1. Remove junk files & strip STL_ prefix
    for p in list(stage_dir.rglob("*")):
        if not p.is_file():
            continue
        fl = p.name.lower()
        if p.suffix.lower() in junk_exts or any(k in fl for k in junk_kws):
            p.unlink(missing_ok=True)
            continue
        if p.name.startswith("STL_") and p.suffix.lower() in {".stl", ".3mf", ".obj"}:
            dst = p.with_name(p.name[4:])
            if not dst.exists():
                p.rename(dst)

    # 2. Build existing MD5 set in target studio to avoid importing duplicates
    existing_hashes: set[str] = set()
    if studio_lib_dir.is_dir():
        for p in studio_lib_dir.rglob("*"):
            if p.is_file() and p.suffix.lower() in {".stl", ".3mf", ".obj"}:
                try:
                    sz = p.stat().st_size
                    with p.open("rb") as fh:
                        h = hashlib.md5(fh.read(65536)).hexdigest() + f":{sz}"
                    existing_hashes.add(h)
                except OSError:
                    pass

    stls_kept = 0
    dups_skipped = 0
    for p in list(stage_dir.rglob("*")):
        if p.is_file() and p.suffix.lower() in {".stl", ".3mf", ".obj"}:
            sz = p.stat().st_size
            with p.open("rb") as fh:
                h = hashlib.md5(fh.read(65536)).hexdigest() + f":{sz}"
            if h in existing_hashes:
                p.unlink(missing_ok=True)
                dups_skipped += 1
            else:
                existing_hashes.add(h)
                stls_kept += 1

    # 3. Remove empty directories
    for dp, _, _ in os.walk(stage_dir, topdown=False):
        p = Path(dp)
        if p != stage_dir and not any(p.iterdir()):
            p.rmdir()

    # 4. Promote cover.* in unit folders where missing
    for dp, _, fn in os.walk(stage_dir):
        p = Path(dp)
        if p.name.lower() in variant_dirs:
            continue
        has_3d = any(f.lower().endswith((".stl", ".3mf", ".obj")) for f in fn)
        if has_3d and not any(f.lower().startswith("cover.") for f in fn):
            imgs = sorted([f for f in fn if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))])
            if imgs:
                try:
                    with Image.open(p / imgs[0]) as im:
                        im.convert("RGB").save(p / "cover.jpg", "JPEG", quality=90)
                except Exception:
                    pass

    return stls_kept, dups_skipped


def run_ingest(dry_run: bool = True, limit: int = 0, package_filter: str = "") -> None:
    cfg = load_config()
    p7z = Path(cfg["paths"]["seven_zip"])
    downloads_dir = Path(cfg["paths"]["downloads_dir"])
    library_dir = Path(cfg["paths"]["library_dir"])
    staging_root = Path(cfg["paths"]["staging_dir"])

    packages = group_download_packages(downloads_dir)
    if package_filter:
        packages = [g for g in packages if package_filter.lower() in g["base"].lower()]
    if limit > 0:
        packages = packages[:limit]

    ready = 0
    incomplete = 0
    for idx, g in enumerate(packages, 1):
        studio = detect_studio(g["base"], cfg)
        col = clean_collection_name(g["base"], studio, cfg)
        status = "READY" if g["complete"] else f"INCOMPLETE ({g['reason']})"
        if g["complete"]:
            ready += 1
        else:
            incomplete += 1
        print(f"[{idx:03d}/{len(packages):03d}] {status:38s} | {g['total_mb']:7.1f} MB | {studio} / {col}")

        if dry_run or not g["complete"]:
            continue

        stage_dir = staging_root / f"job_{int(time.time())}_{idx}"
        try:
            # Verify integrity with 7z test first
            test_res = subprocess.run([str(p7z), "t", str(g["entry_file"])], capture_output=True, text=True)
            if test_res.returncode != 0:
                print(f"  [SKIP] Falló 7z test en {g['entry_file'].name}")
                continue
            extract_recursive(g["entry_file"], stage_dir, p7z)
            studio_dir = library_dir / studio
            kept, dups = apply_estandar_dablaan(stage_dir, studio_dir, cfg)
            target_col_dir = studio_dir / col
            if kept > 0:
                target_col_dir.mkdir(parents=True, exist_ok=True)
                shutil.copytree(stage_dir, target_col_dir, dirs_exist_ok=True)
            print(f"  [OK] Importados {kept} STLs únicos ({dups} duplicados omitidos) -> {target_col_dir}")

            if DB_PATH.is_file():
                conn = sqlite3.connect(str(DB_PATH))
                ensure_ingest_table(conn)
                conn.execute(
                    "INSERT INTO ingest_jobs (package_name, studio, collection_name, status, files_count, stls_imported, dups_skipped, message) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (g["base"], studio, col, "IMPORTED", len(g["files"]), kept, dups, str(target_col_dir)),
                )
                conn.commit()
                conn.close()
        finally:
            shutil.rmtree(stage_dir, ignore_errors=True)

    print(f"\nRESUMEN: total={len(packages)}, READY={ready}, INCOMPLETE={incomplete}, dry_run={dry_run}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Motor de ingesta Estándar Dablaan")
    parser.add_argument("--dry-run", action="store_true", help="Solo auditar y clasificar sin extraer ni modificar disco")
    parser.add_argument("--limit", type=int, default=0, help="Procesar máximo N paquetes")
    parser.add_argument("--package", type=str, default="", help="Filtrar por nombre de paquete")
    args = parser.parse_args()
    run_ingest(dry_run=args.dry_run, limit=args.limit, package_filter=args.package)


if __name__ == "__main__":
    main()
