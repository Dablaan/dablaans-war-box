# Bitácora del Proyecto — Dablaan's War Box (`e:\Impresiones 3D`)

> **Propósito:** Registro vivo e histórico del proyecto para mantener trazabilidad completa de arquitectura, cambios, incidencias, backlog y estado actual entre sesiones. **Leer este archivo al iniciar cualquier nueva conversación.**

---

## 1. Estado Actual del Sistema (Snapshot)

- **Nombre oficial del proyecto / Webapp:** **Dablaan's War Box**
- **Hardware / Impresora objetivo:** Bambu Lab P2S (FDM) con **OrcaSlicer** -> prioridad a `.stl`, `.3mf`, variantes `Supportless`, `FDM`, `Unsupported`, y acceso directo a la carpeta en Windows Explorer.
- **Estado de la Webapp (`webapp/`):**
  - MVP en **modo solo-lectura** corriendo localmente en `http://127.0.0.1:8000` (arranque 1-clic con `Iniciar_Webapp.bat`).
  - Entorno aislado en `webapp\.venv\` (FastAPI, Uvicorn, Pillow) sin interferir con `venv\` del agente de Telegram.
  - Base de datos SQLite en `webapp\data\library.db` + miniaturas WebP cacheadas en `webapp\data\covers\` (arquitectura desacoplada lista para exportar en el futuro a una web privada sin los STLs).
  - Módulos activos: **Biblioteca 3D** (vista dual *Árbol Inteligente* / *Fichas Orynt3D* + visor 3D Three.js `.stl`/`.3mf`), **Monitor de Cola Telegram** (`cola_descargas.json` + `descargas/`), **NAS & Discos** (`C:`, `D:`, `Z:` + fallback de auditoría).
- **Estado de Orynt3D:**
  - `C:\Users\David\tools\blindar_biblioteca_orynt3d.py` actualizado el 25/11/2026 a **modo incremental seguro** (guarda backup automático, exige `Orynt3D.exe` cerrado, respeta `_id`, `cover`, `name`, `notes`, `tags` y `collections`).
  - Colección `col_fc_whispers` añadida a `stlm-collections.db` (`62` colecciones, `0` IDs faltantes sobre los `554` modelos).
- **Estado de Descargas Pendientes de Procesar:**
  - En `descargas/` hay ~60 archivos (~74,86 GB) en espera intencionada mientras completamos el repaso de la biblioteca (Paso 1) y la nueva estructura de ingesta (Paso 2).
- **Seguridad y Git:**
  - Repositorio Git local inicializado protegiendo `.env`, sesiones `.session`, binarios pesados y excluyendo los scripts legacy de la raíz sin sanear (`/*.py`, excepto `fast_telethon_helper.py` verificado limpio).

---

## 2. Reglas Operativas del Proyecto (Estándar Dablaan)

1. **Estándar físico en `D:\Biblioteca_3D` (Explorador = Webapp):**
   - Jerarquía limpia: `<Estudio>\<Colección>\<Unidad>` (1 carpeta = 1 modelo/unidad real).
   - Dentro de cada unidad: variantes ordenadas (`Supported`, `Unsupported`, `FDM`, `Bases`, `Renders`) y portada `cover.jpg`/`cover.png` en raíz; **cero** carpetas `Pack`/`STL Boost`, **cero** STLs promocionales/QR, **cero** carpetas vacías, **cero** `_`/fechas/`- PlanetSTL` en nombres.
2. **Seguridad 100% durante la transición:** Nunca tocar `D:\Biblioteca_3D`, `descargas/`, `cola_descargas.json` ni `stlm-models.cache` sin backup previo y validación explícita.
2. **En el repaso de biblioteca:**
   - **Ajustes pequeños** (reglas de agrupación de carpetas, detección de portadas, pequeños retoques de UI): se aplican al vuelo y se registran aquí.
   - **Funcionalidades nuevas** (edición desde webapp, nuevas automatizaciones, etc.): se añaden al **Backlog (Sección 4)** para ejecutarlas cuando la vista del MVP esté casi perfecta.
3. **Cero secretos en Git:** Nunca añadir valores reales de `API_ID`, `API_HASH`, `PHONE`, `MMF_API_KEY` o archivos `.session`/`.env` al control de versiones.

---

## 3. Histórico Cronológico de Cambios (Changelog)

### [2026-11-29] — Limpieza Post-Watcher + Reindexado Completo (`1.053` Orynt / `1.720` Smart)
- Procesados **169 de 170** archivos de `descargas/` por el watcher legacy (`190,08 GB` libres en `C:`, backup temporal en `D:\Backup_Impresiones_3D_Pendiente_NAS`).
- Ejecutada limpieza integral (*Estándar Dablaan*): reubicadas carpetas mal clasificadas (`Artisan Guild` fuera de `Dragon Trappers`, `Highlands`/`OPR` fuera de `Otros Creadores`, `Cast N Play` a `Otros Creadores`), eliminado duplicado `Arbiter Orks`, purgados `278` archivos `__MACOSX`/`._*`, quitados `3.308` prefijos `STL_`, limpiados nombres de colección (`140` carpetas), eliminados **`3.416` STLs duplicados MD5** y `148` carpetas vacías.
- **Resultado:** Orynt3D blindado (**`1.053` modelos reales**), `Dablaan's War Box` reindexada (**`1.053` Orynt / `1.720` Smart** en `62,73s`), y catálogo móvil actualizado en `docs/`.

### [2026-11-29] — Inicio Paso 2: `.env`, `config/studios.json` y Motor de Ingesta (`ingest.py`)
- Creado `.env` seguro (protegido en `.gitignore`) y [config/studios.json](file:///e:/Impresiones%203D/config/studios.json) con las reglas de estudios, basura/promos y variantes del **Estándar Dablaan**.
- Creado [ingest.py](file:///e:/Impresiones%203D/webapp/ingest.py) (con `--dry-run`, detección de multi-parte incompletos, staging seguro en `D:\_staging_ingest\`, deduplicación MD5 y registro en SQLite `ingest_jobs`), manteniendo intactos los 2 agentes legacy hasta verificación completa.
- Auditada `descargas/` con `--dry-run`: **`132` paquetes** (`170` archivos, `167,71 GB`) → **`130` listos (`READY`)** y **`2` incompletos** detectados antes de extraer (`Oni Clan` falta `part1`, `Quest for Goldvein` falta `.zip`).
- **Piloto real (`Arbiter Miniatures`):** Procesado `Arbiter_Miniatures_202609_Orks!_Part_1_Heavy_Melee_Supportless.zip` → `Arbiter Miniatures/Monthly_Releases/2026_09_Orks_Part_1_Heavy_Melee` (`3` STLs únicos, `Supportless`, portada oficial MMF, actualizado en Orynt3D `624` modelos y `library.db` `707` Smart). Mejorado `ingest.py` para evitar subcarpetas `X/X` al descomprimir zips internos.

### [2026-11-29] — Estandarización Final por Colección (`Bases`/`Escenografía` + `STL_` + Orynt3D)
- Reagrupadas **Bases y Escenografía por colección** (no por estudio) en `Lost Kingdom Miniatures` (`Cuetzpal Empire`, `Undying Dynasties`, `Kingdom of Mercia`, `Magmhorin Realm`) y `One Page Rules` (`Saurians Fantasy/Escenografia`), con regla fija en [indexer.py](file:///e:/Impresiones%203D/webapp/indexer.py).
- Eliminados **`4.971` prefijos `STL_`** en nombres de archivo en toda `D:\Biblioteca_3D` (verificado `STL_prefix=0`, `empty=0`, `bad_dirs=0` en los 18 estudios).
- Actualizado Orynt3D (`623` modelos, `617` metadatos preservados), reindexado (`623` Orynt / `706` Smart) y actualizado catálogo móvil (`715` / `706` fichas en `docs/`).

### [2026-11-29] — `Lost Kingdom Miniatures`: Bases/Escenografía Agrupadas + Portadas desde Web Oficial
- Agrupados todos los sets de peanas en `Lost Kingdom Miniatures/Bases` (`5` bloques, `1` ficha con portada) y toda la escenografía en `Lost Kingdom Miniatures/Escenografia` (`25` elementos, `1` ficha con portada) en [indexer.py](file:///e:/Impresiones%203D/webapp/indexer.py).
- Unificada `Chameleon Heroine V2` (`4 → 1` ficha con `Supported`/`Unsupported` y portada oficial de `lostkingdomminiatures.com`) y optimizado el visor 3D en [app.js](file:///e:/Impresiones%203D/webapp/static/app.js) (`setPixelRatio(<=1.25)` + `high-performance`).
- Actualizado Orynt3D (`blindar_biblioteca_orynt3d.py`: `651` modelos, `649` metadatos preservados) y reindexado completo (`651` Orynt / `707` Smart). Nota: las `5` unidades de `December Release Magmhorin` (`Berserkers`, `Bulthaur hero`, `Bulthaurs`, `Golems`, `Slaver`) quedan sin portada propia al no devolver coincidencia automática en la web.

### [2026-11-29] — Limpieza Global de Nombres y Envoltorios + Catálogo Móvil Actualizado
- Ejecutado repaso global en disco (`global_polish.py`) e [indexer.py](file:///e:/Impresiones%203D/webapp/indexer.py): renombradas **`139` carpetas**, aplanados **`15` envoltorios redundantes**, eliminados prefijos de estudio/fechas (`Arbiter - YYYY-MM:`, `Highlands Miniatures -`, `Dragon Trapper's Lodge -`, `Avatars of War`, `UNSUPPORTED`, `10_Warhammer_y_Mordheim`) y normalizadas mayúsculas (`Dwarf Artillery Set`, etc.).
- Reindexado completo (`628` Orynt / `753` Smart en `8,68s`) y actualizado el catálogo móvil en `docs/` (`753` fichas, `643` portadas WebP, `15,88 MB`).

### [2026-11-29] — Pulido Ultra-Definido de `One Page Rules`
- Aplanadas las `57` carpetas envoltorio redundantes (`Unit/Unit/...`), fusionadas `8` unidades partidas/duplicadas (`Mummified_Undead`, `Saurians_Fantasy`), acortados **`132` nombres** de unidad sin prefijos de ejército/estudio y promovidas todas las portadas a raíz (`cover.*`).
- Resultado en `One Page Rules`: **`155` fichas Smart = `155` Orynt (`7.893` STLs, `0` sin portada)**. Reindexado global: `628` Orynt / `753` Smart en `8,57s`.

### [2026-11-29] — Colecciones Filtradas por Estudio + Tarjetas de Colección en Búsqueda + Sinónimos
- Actualizado [server.py](file:///e:/Impresiones%203D/webapp/server.py), [app.js](file:///e:/Impresiones%203D/webapp/static/app.js) y [styles.css](file:///e:/Impresiones%203D/webapp/static/styles.css):
  - El selector superior de **Colección** ahora se filtra automáticamente según el **Estudio** seleccionado en la barra lateral y agrupa por `collection_name` (corrigiendo la duplicación de `Mummified Undead` en `1` sola colección de `14` unidades).
  - Al buscar en el cuadro de búsqueda (ej. `saurians`), aparecen al principio tarjetas **`📦 COLECCIÓN`** con foto de grupo/representativa y acceso directo, más sinónimos (`saurians` ↔ `lizardmen` / `cuetzpal` / `seraphon`) para incluir `Lizardmen of Falgor (Artisan Guild)`.
  - Corregido `POST /api/mmf/set-cover` para guardar siempre en `cover.jpg` raíz cuando la unidad no tiene portada en `library.db` (promovidas también las `5` portadas pendientes de `Monstrous Encounters`, quedando con `0` sin portada).

### [2026-11-29] — Limpieza y Desempaquetado Bloque C5 (`One Page Rules`) + Renombrado `0X_`
- Desempaquetados por unidad `Saurians_Fantasy/Army_Bundle_2`, `Mummified_Undead/Army_Bundle_2021_10` y `Dwarf_Guilds/dwarf_guild` en `D:\Biblioteca_3D\One Page Rules`.
- Eliminados **`1.236` STLs duplicados MD5**, limpiados **`141` nombres de carpeta** (`- PlanetSTL`, `@tridrob`, `(PS)`, fechas) y alineado Smart View (`163` fichas Smart = `163` Orynt, `7.893` STLs únicos, `57` sin portada propia). Verificado `/api/file3d` `200 OK` en modelos de OPR.
- **Carpetas alfabéticas:** Renombradas **5 de las 6** pendientes (`Arbiter Miniatures`, `Titan Forge Miniatures`, `Artisan Guild`, `Fleshcraft Studio`, `Avatars of War`). Solo queda `01_Tired_World_Studio` bloqueada por Windows (`Acceso denegado`). Reindexado final: `636` Orynt / `761` Árbol Inteligente en `8,65s` (`636/636` metadatos preservados en Orynt3D).
- **Siguiente paso (próxima sesión):**
  1. Dar el visto bueno a `One Page Rules (C5)` en `http://127.0.0.1:8000` (tras `F5`).
  2. Hacer un **repaso global final a toda la biblioteca** aplicando uniformemente todos los criterios aprendidos (incluyendo portadas faltantes en `Vae Victis`/`OPR`, renombrar `01_Tired_World_Studio` y actualizar el catálogo móvil en GitHub Pages).
  3. Pasar al **Paso 2** (unificación de vista única + desinstalación segura de Orynt3D + motor de ingesta para las ~60 descargas).

### [2026-11-29] — Alineación Bloque C3 (`Highlands Miniatures`) y C4 (`Arbiter Miniatures`)
- Añadidas reglas en [indexer.py](file:///e:/Impresiones%203D/webapp/indexer.py) para alinear **Árbol Inteligente** con el orden de **Orynt3D** en `Highlands Miniatures` (`54` fichas, `0` sin portada) y `Arbiter Miniatures` (`0` sin portada). Reindexado completo: `592` Orynt / `911` Smart en `15,17s`.

### [2026-11-29] — Galería de Renders Múltiples + Limpieza Bloque C1 (`Vae Victis`) y C2 (`Dungeon Classics`)
- **Galería de renders en ficha (`webapp/`):** Añadido `/api/image` y `renders` en [server.py](file:///e:/Impresiones%203D/webapp/server.py) + tira de miniaturas en [index.html](file:///e:/Impresiones%203D/webapp/static/index.html), [styles.css](file:///e:/Impresiones%203D/webapp/static/styles.css) y [app.js](file:///e:/Impresiones%203D/webapp/static/app.js) para ver renders individuales de subcarpetas (ej. `Bandit 1`, `Bandit 2`, `Bandit 3`) dentro de la misma ficha (corregido `escHtml` → `esc`).
- **Buscador de portadas MyMiniFactory (`webapp/`):** Añadidos `GET /api/mmf/search` y `POST /api/mmf/set-cover` en [server.py](file:///e:/Impresiones%203D/webapp/server.py) + botón `🔍 Buscar en MMF` en el modal para buscar y guardar portadas oficiales directamente como `cover.jpg` en disco y actualizar `library.db` al instante.
- **Dungeon Classics (`Bloque C2`):** Aplanadas carpetas doblemente anidadas (`X/X`), eliminados `6` STLs duplicados de `Stirge` en `Twigs`, normalizado `Bandits` en `Supported/Bandit 1..3` y `Unsupported/Bandit 1..3`, quitados `201` prefijos `STL_` en nombres de archivo, eliminadas `240` imágenes duplicadas en disco y deduplicada por MD5 la galería en [server.py](file:///e:/Impresiones%203D/webapp/server.py) (`41` fichas, `390` STLs, `0` sin portada).
- **Vae Victis Miniatures (`Bloque C1`):** Eliminados `373` STLs duplicados MD5 (y `PREVIOUS_KITS` redundante en `Vol 09`), eliminadas `108` imágenes duplicadas, movido `Previous Kits - Hands Arms Props` a raíz, limpiados prefijos `VVM_*`/`_`, y alineado Smart View por unidad (`63` fichas Smart / `67` Orynt, `1.722` STLs, `0` sin portada; `blindar_biblioteca_orynt3d.py`: `592` modelos; `indexer.py`: `592` Orynt / `1.338` Smart en `27,72s`).

### [2026-11-27] — Catálogo Web Móvil Estático (`docs/`) + Publicación GitHub Pages
- Creado exportador seguro [export_mobile.py](file:///e:/Impresiones%203D/webapp/export_mobile.py) que genera `docs/data/catalog.json` (748,2 KB) y copia `679` miniaturas WebP a `docs/covers/` (`16,81 MB` totales), **100% libre de credenciales, rutas locales, STLs o renders pesados**.
- Creada interfaz responsiva móvil (`docs/index.html`, `docs/styles.css`, `docs/app.js`) con búsqueda instantánea, cambio de vista (*Árbol* / *Orynt3D*), filtros plegables en móvil (Estudio, Colección, Supportless/FDM/Presupported/Unsupported/.3MF/Con portada) y ficha detalle.

### [2026-11-26] — Organización Bloque B5 (`Lost Kingdom`) y B6 (`Tired World Studio`) + Plan Seguro Orynt3D
- **Tired World Studio (`Bloque B6`):** Eliminada carpeta duplicada `TWHX019 19 Latchkey Row` (idéntica a `19 Latchkey Row`) y añadida regla en `webapp/indexer.py` para agrupar por edificio en `Hexengarde/` (`58` fichas Smart = `58` edificios, `1.116` STLs, `0` sin portada).
- **Lost Kingdom Miniatures (`Bloque B5`):** Invertidas las carpetas `Pre-supported`/`Supported` y `Unsupported` para unificar cada unidad (`Kingdom of Mercia`, `Warriors of the Dark Gods Vol 1` y `Vol 4`, `Undying Dynasties Vol 1` y `Bases and Assets`, `Cuetzpal Empire Remastered Vol 1` y `Vol 2`), aplanadas carpetas anidadas en `Magmhorin Realm`, eliminados guiones bajos/`05_KS_` y eliminado duplicado `Diorama exclusive` en `Cuetzpal KS Exclusives`. Resultado Smart: `143` fichas por unidad (`2.140` STLs, solo `5` sin portada en `December Release Magmhorin`, cuyos renders están en la carpeta padre).
- **Reindexado y Orynt3D:** `blindar_biblioteca_orynt3d.py` (`577` modelos, `545` metadatos preservados) + `indexer.py` (`577` Orynt / `1.465` Smart en `17,35s`).
- **Backlog:** Añadido punto 6 (**Unificación de vista única + Desinstalación segura de Orynt3D**).

### [2026-11-26] — Carpetas Alfabéticas sin Números + Limpieza Bloque B3–B4
- **Renombrado alfabético en `D:\Biblioteca_3D`:** Eliminados prefijos numéricos (`00_`..`17_`) en `12` carpetas raíz y migradas sus rutas en `stlm-models.cache` (`552/552` metadatos preservados). Quedaron `6` bloqueadas por ventanas/apps abiertas (`01_Tired_World_Studio`, `02_Arbiter_Miniatures`, `04_Titan_Forge_Miniatures`, `09_Artisan_Guild`, `12_Fleshcraft_Studio`, `13_Avatars_of_War`); `blindar_biblioteca_orynt3d.py`, `watcher_descargas_3d.py` e `indexer.py` ya soportan ambos formatos indistintamente.
- **Warhammer & Mordheim (`Bloque B3`):** Eliminados `9` STLs duplicados MD5 y alineado Smart View con las `24` fichas de Orynt3D.
- **Crippled God Foundry (`Bloque B4`):** Eliminados `31` STLs duplicados MD5 y alineado Smart View con las `10` fichas de Orynt3D.
- **Monstrous Encounters (`Bloque B4`):** Limpiados sufijos `NS_32mm` / `32mm_PS` / `Jul-7-2025`, unificado `Mounted Wights` (`Supported` + `Unsupported`), eliminados `19` STLs duplicados MD5 y organizada la vista Smart en `18` fichas por unidad (1 por tropa).

### [2026-11-26] — Limpieza Bloque B2 (`Titan Forge`) y Borrado de `Etsy/` (~45 GB)
- **Espacio recuperado (`Etsy/`):** Verificado 0 STLs faltantes frente a `D:\Biblioteca_3D\04_Titan_Forge_Miniatures` y respaldo en NAS (`05_TitanForge_Orcos_y_Goblins`); eliminada `e:\Impresiones 3D\Etsy` liberando ~45 GB en `C:`.
- **Titan Forge (`Badlands_Orcs` y `RPG Mortal Enemies`):**
  - Eliminado duplicado `Badlands_Orcs\Grunts` (54 STLs repetidos 100% en `Orc Grunts`).
  - Fusionado `Bases` + `Bases and Terrain` en una sola carpeta (32 únicos movidos, 74 duplicados eliminados).
  - Eliminados **199 STLs sueltos en raíz** (`195` en `Badlands_Orcs` + `4` en `RPG Set 03`) ya existentes con idéntico MD5 en subcarpetas `28mm`/`32mm`/`Bases`.
  - Limpiados nombres de carpetas RPG (`RPG Mortal Enemies - Set 03`, `Set 37 (Ankheg & Mephits)`, `Set 38`).

### [2026-11-26] — Limpieza Bloque A en Disco + Mejoras al Vuelo en Webapp
- **Webapp (`Dablaan's War Box`):**
  - Al abrir una ficha, muestra por defecto **la portada en grande en alta resolución** (`GET /api/cover-full/{id}`) con selector `🖼️ Portada` / `🧊 Visor 3D` en la barra superior.
  - Corregido bug de acumulación de mallas y rendimiento en el visor 3D (`loadRequestId`, `clearActiveMesh()` al cerrar modal, pausa de `requestAnimationFrame` cuando no está visible).
  - Añadido botón `📋 Copiar Ruta` junto a `📂 Abrir Carpeta en Windows` (nota: `Abrir Carpeta` requiere arrancar la app desde la sesión de escritorio del usuario con `Iniciar_Webapp.bat`).
  - Corregidas claves con guion bajo en `VARIANT_DIR_NAMES` (`28mm supported`, `32mm unsupported`, etc.), reduciendo tarjetas sueltas a `1.613` en Árbol Inteligente.
- **Limpieza física en `D:\Biblioteca_3D` y Orynt3D:**
  - **Modelismo RC:** Eliminado `11_Otros_Creadores/Aviones_RC` del disco y `col_aviones` de `stlm-collections.db` (`61` colecciones activas).
  - **Fleshcraft Studio:** Eliminados 12 STLs de publicidad idénticos (`MD5 b9517e751b201611e3a4d1303dcc840c`, `406.284 B`) y corregido `Nooseward Fusiliers`.
  - **Dragon Trappers Lodge:** Plegados `Rainbow Serpent` y `Rattlesnake Hydra` en fichas únicas (`branches`, `tree`, `whole` añadidos a `VARIANT_DIR_NAMES`), y corregidos `Sir Studius` y `Giant Venemous Snakes`.
  - **Avatars of War:** Limpiadas las carpetas en disco (eliminados `_`, fechas y `- PlanetSTL`), unificados `Beastman Warriors` y `Minotaurs Multipart` (`Supported` + `Unsupported`), eliminado el duplicado `Minotaur_Regiment` (conservando renders) y organizados `Skeletons - Batch 1/2/3`.
  - **Turnip28:** Aplanado `Pets/Turnip28 - Pets` recuperando su portada.

### [2026-11-26] — Paso 0: Marca `Dablaan's War Box`, Bitácora, Git Seguro y Fix Bloque A4
- Renombrado oficial de `STL Studio` a **Dablaan's War Box** en `webapp/server.py`, `webapp/static/index.html` y `Iniciar_Webapp.bat`.
- Creada `BITACORA.md` y `.gitignore` estricto (excluyendo secretos, sesiones, entornos virtuales, cachés binarios y scripts legacy sin sanear).
- Escaneo de seguridad previo al primer commit: detectados 50 scripts legacy en raíz con credenciales hardcodeadas (dejados fuera de tracking en `.gitignore` hasta su saneamiento en Fase 3).
- **Fix Bloque A4 en `webapp/indexer.py`:**
  - Añadidas `stl_3d_files` / `stl_files` a `VARIANT_DIR_NAMES`.
  - Protegidos los aviones bajo `Aviones_RC` como fichas atómicas en Árbol Inteligente.
  - Heredado `creator` desde `orynt_match` en Árbol Inteligente para que `Modelismo RC` y `Turnip28` aparezcan con su estudio propio en lugar de agruparse bajo `Otros Creadores`.

### [2026-11-25] — Prototipo MVP `STL Studio` + Blindaje Incremental de Orynt3D
- **Orynt3D (`C:\Users\David\tools\blindar_biblioteca_orynt3d.py`):**
  - Implementado modo incremental respetuoso (`--reset` opcional, `--dry-run`), bloqueo si `Orynt3D.exe` está abierto, backups automáticos con timestamp en `C:\Users\David\tools\backups_orynt3d\` y escritura atómica `.tmp`.
  - Añadida `col_fc_whispers` a `stlm-collections.db` (`62` colecciones, `554/554` modelos consistentes).
- **Webapp MVP (`webapp/`):**
  - Creado entorno aislado `webapp\.venv`, `config.py`, `indexer.py` (SQLite + thumbnails WebP), `server.py` (FastAPI) y frontend completo con Three.js (`STLLoader` + `3MFLoader` + `OrbitControls` offline en `static/vendor/`).
  - Verificado en navegador (`http://127.0.0.1:8000`) con `554` fichas Orynt3D / `1.679` fichas Smart, visor 3D operativo, monitor de cola Telegram y estado de discos/NAS con fallback a auditoría guardada.

### [2026-11-24] — Auditoría Técnica Completa del Ecosistema
- Auditados subsistemas de descargas, búsqueda/catálogo (~27 scripts), integración Telegram, carpeta `Etsy/` (45,15 GB con ~9 GB de duplicados), testing y esquemas JSON. Documentado en `handover_descargas.md`, `handover_orynt3d.md`, `arquitectura_y_resolucion_orynt3d.md` y `registro_problemas_y_soluciones.md`.

---

## 4. Checklist de Repaso de Biblioteca (Bloques A → B → C)

- [x] **Bloque A1:** `Fleshcraft Studio` (15 fichas, 12 STLs de publicidad eliminados, nombre corregido)
- [x] **Bloque A2:** `Avatars of War` (14 fichas limpias en disco, duplicado `Minotaur_Regiment` eliminado)
- [x] **Bloque A3:** `Dragon Trappers Lodge` (26 fichas limpias, `Rainbow Serpent` y `Rattlesnake Hydra` unificados)
- [x] **Bloque A4:** `Modelismo RC` (eliminado) & `Turnip28` (2 fichas con portada)
- [x] **Bloque B1:** `Artisan Guild` (32 fichas Smart = 32 Orynt, eliminadas 2 carpetas `Pack\` duplicadas con promos)
- [x] **Bloque B2:** `Titan Forge Miniatures` (duplicados `Grunts`, `Bases` y 199 STLs sueltos eliminados; nombres RPG limpios)
- [x] **Bloque B3:** `Warhammer & Mordheim` (24 fichas Smart = 24 Orynt, 9 STLs duplicados eliminados)
- [x] **Bloque B4:** `Crippled God Foundry` (10=10, 31 dups eliminados) & `Monstrous Encounters` (18 unidades limpias, 19 dups eliminados)
- [x] **Bloque B5:** `Lost Kingdom Miniatures` (143 unidades en Árbol Inteligente, `Supported`+`Unsupported` unificados)
- [x] **Bloque B6:** `Tired World Studio` (*Hexengarde*, 58 edificios = 58 en Orynt3D, 0 sin portada)
- [x] **Bloque C1:** `Vae Victis Miniatures` (373 STLs y 108 imágenes dup. eliminados; *pendiente completar portadas al final*)
- [x] **Bloque C2:** `Dungeon Classics` (*Phandalin*, 41 unidades = 41 Orynt3D, `Bandits` normalizado y galería multi-render)
- [x] **Bloque C3:** `Highlands Miniatures` (54 fichas Smart = 54 Orynt, 0 sin portada)
- [x] **Bloque C4:** `Arbiter Miniatures` (alineado con Orynt3D, 0 sin portada)
- [x] **Bloque C5:** `One Page Rules` (desempaquetados `Saurians Army_Bundle_2`, `Mummified_Undead Army_Bundle_2021_10` y `Dwarf_Guilds`, eliminados `1.236` STLs dup., limpiados `141` nombres)

---

## 5. Backlog de Funcionalidades Nuevas (Post-MVP Visual)

1. **Edición directa desde la Webapp (Escritura v1):** Editar título, notas, tags y colección; seleccionar/subir portada o buscar render oficial vía MyMiniFactory (`mmf_fetcher`) con 1 clic; unir/dividir fichas.
2. **Consolidación y seguridad de código (`3d-pipeline`):** Mover todas las claves (`Telegram API`, `MMF_API_KEY`, teléfono) a `.env`, crear `config/studios.yaml` único y sanear/archivar los ~80 scripts legacy.
3. **Motor único de ingesta + Backup NAS:** Botón/servicio transaccional en SQLite (`READY_FOR_INGEST` → `7z` → `D:\Biblioteca_3D` → verificación MD5 en `Z:\` → limpieza segura de `descargas/`) para procesar las ~60 descargas acumuladas.
4. **Limpieza de modelos propios (Blender) y deduplicación global de peanas (`Bases/`):** Auditar peanas idénticas repetidas entre distintos packs/estudios e integrar diseños propios de Blender (`STL/`) en el catálogo.
5. **Exportador Web Privada (Cloud Read-Only):** Empaquetado ligero de `library.db` + `data/covers/` para desplegar en web privada externa sin STLs.
6. **Unificación de vista única + Desinstalación segura de Orynt3D:** Cuando termine el repaso completo, dejar una sola vista oficial (**Árbol Inteligente / Estándar Dablaan**) y antes de desinstalar Orynt3D ejecutar un volcado/migración de seguridad (`cover.*`, tags, notas y colecciones desde `%AppData%\orynt3d\User Storage\` hacia `D:\Biblioteca_3D` / `library.db` + backup de `User Storage`) para no perder ningún metadato ni depender de `Orynt3D`.
