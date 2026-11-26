"""Central configuration for the 3D STL Library & Pipeline Webapp."""
from __future__ import annotations

import os
from pathlib import Path

WEBAPP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = WEBAPP_DIR.parent

DATA_DIR = WEBAPP_DIR / "data"
DB_PATH = DATA_DIR / "library.db"
COVERS_CACHE_DIR = DATA_DIR / "covers"
STATIC_DIR = WEBAPP_DIR / "static"

LIBRARY_DIR = Path(os.getenv("LIBRARY_DIR", r"D:\Biblioteca_3D"))
NAS_BACKUP_DIR = Path(os.getenv("NAS_BACKUP_DIR", r"Z:\Backup_Impresiones_3D"))
NAS_PENDING_DIR = Path(os.getenv("NAS_PENDING_DIR", r"D:\Backup_Impresiones_3D_Pendiente_NAS"))

ORYNT_STORAGE_DIR = Path(
    os.getenv("ORYNT_STORAGE_DIR", Path.home() / "AppData" / "Roaming" / "orynt3d" / "User Storage")
)
ORYNT_CACHE_PATH = ORYNT_STORAGE_DIR / "stlm-models.cache"
ORYNT_COLLECTIONS_PATH = ORYNT_STORAGE_DIR / "stlm-collections.db"

QUEUE_FILE = PROJECT_ROOT / "cola_descargas.json"
DOWNLOADS_DIR = PROJECT_ROOT / "descargas"
NAS_AUDIT_FILES = [
    PROJECT_ROOT / "auditoria_nas_completa.json",
    PROJECT_ROOT / "auditoria_3d_nas_detallada.json",
]

MODEL_3D_EXTENSIONS = {".stl", ".3mf", ".obj"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
COVER_FILENAMES = ("cover.jpg", "cover.png", "cover.jpeg", "cover.webp")
