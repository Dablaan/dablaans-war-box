# Arquitectura, Diagnóstico y Plan de Consolidación de Orynt3D

**Fecha:** 25 de noviembre de 2026  
**Proyecto:** `e:\Impresiones 3D` / Biblioteca `D:\Biblioteca_3D`  
**Objetivo:** Documentar de forma permanente las causas raíz de los fallos en Orynt3D, el contrato estándar de carpetas y el plan de acción para el piloto de desdoblamiento de colecciones (*Arbiter Miniatures KS01–KS07*).

---

## 1. Diagnóstico: Causas Raíz de los Problemas en Orynt3D

Al analizar el comportamiento real de la biblioteca y descompilar el núcleo Electron de Orynt3D (`C:\Users\David\AppData\Local\Programs\orynt3d\resources\app.asar`), se identificaron **6 causas exactas**:

| # | Problema Observado | Causa Raíz Técnica | Solución Permanente |
| :- | :--- | :--- | :--- |
| **1** | **Al reescanear desaparecían tags/colecciones y se creaban miles de fichas huérfanas** (`Supported`, `Kit I`, `Base`) | El escáner nativo usa por defecto `modelMode: 0` (`INHERIT`) y `propagation: 0` (`PROPAGATE`). Toda subcarpeta con `.stl` sin bloqueo explícito se convierte en un modelo nuevo sin tags ni colección. | Blindaje nativo en `config.orynt3d`: `modelMode: 2` (`ALWAYS`) + `propagation: 1` (`SUPPRESS`) en la raíz del modelo, y `modelMode: 1` (`NEVER`) en todas las subcarpetas. |
| **2** | **Un mismo lanzamiento partido en 2 o 3 fichas** (*Wood Elves FDM* vs *Resin*, *Halflings 1*) | Los estudios/uploaders empaquetan de forma inconsistente (a veces un zip único, a veces un zip por soporte). Al descomprimirlos en carpetas hermanas, Orynt3D genera una ficha por cada carpeta. | Unificación física previa: **una sola carpeta por lanzamiento/unidad**, conteniendo dentro las subcarpetas de variantes (`Adv FDM/`, `Resin/`, `Supportless/`) con `modelMode: 1`. |
| **3** | **Colecciones ausentes o mezcladas** (*Dragonology 101*, *Throne of the Serpent Queen*, *Phandalin*) | Orynt3D no deduce colecciones por nombre de carpeta. Si la colección no existe en `stlm-collections.db` o el script asigna un ID genérico (`col_dtl_trappers`), todas las fichas caen en el mismo contenedor. | Registro explícito de colecciones padre/hija en `stlm-collections.db` y mapeo determinista por ruta en el script de catalogación. |
| **4** | **Contaminación cruzada de tags** (filtrar por `ratmen` y aparecer goblins) | El etiquetado por palabras clave inspeccionaba nombres sueltos (`Giant Rats`, `Vermin Speaker` dentro de *Midnight Goblins*) sin validar la facción real de la carpeta padre. | Reglas de higiene estricta por ruta de facción (`determine_tags()` en `blindar_biblioteca_orynt3d.py`). |
| **5** | **Portadas repetidas o ausentes** (imagen de Halflings en 12 meses de Arbiter) | Cada estudio usa convenciones distintas (`0Render/Square`, `Images/`, `Product Thumbnails_*`). Un fallback antiguo copió una imagen comodín por defecto cuando faltaba portada en raíz. | Prioridad estricta de `cover.jpg`/`cover.png` específico en raíz + descarga oficial desde la API de MyMiniFactory (`mmf_fetcher.py`). |
| **6** | **Cambios revertidos al cerrar/abrir Orynt3D** | **(a)** Orynt3D mantiene su estado en RAM y sobrescribe `stlm-models.cache` al cerrarse.<br>**(b)** El script `blindar_biblioteca_orynt3d.py` forzaba `"cover": null` y regeneraba metadatos desde cero, pisando portadas elegidas manualmente en la UI. | Operar siempre con `orynt3d.exe` cerrado y actualizar `blindar_biblioteca_orynt3d.py` a **modo incremental respetuoso** (preservar `cover`, `name`, `tags` y `collections` ya personalizados). |

---

## 2. Caso Específico: Reversión de Portadas en la UI

Cuando se selecciona otra imagen de la carpeta como portada dentro de Orynt3D y al cerrar/abrir vuelve la anterior, intervienen dos mecanismos:

1. **Reseteo de `"cover": null` por script:** En `config.orynt3d` (`modelmeta.cover`) y en `stlm-models.cache` (`userdata.cover`), el script de blindaje fijaba el valor a `null`. Con `cover: null`, Orynt3D vuelve a cargar automáticamente el archivo `cover.jpg` / `cover.png` de la raíz de la carpeta.
2. **Prioridad de `cover.jpg` y caché de miniaturas:** Orynt3D cachea miniaturas en `%APPDATA%\orynt3d\User Storage\Covers\orynt3dCovers`. Si el archivo físico en disco sigue llamándose `cover.jpg` y se produce cualquier recarga/reescaneo sin persistir la ruta alternativa, vuelve a imponerse `cover.jpg`.

**Regla de solución:**
* En el script de blindaje: **leer y conservar** `modelmeta.cover` / `userdata.cover` si ya tiene valor distinto de `null`.
* A nivel de disco: si se desea que una imagen concreta sea la portada fija e indestructible de una ficha, renombrar/copiar esa imagen a `cover.jpg` (o `cover.png`) en la raíz de la carpeta del modelo.

---

## 3. Contrato Estándar de Carpetas (Sistema Definitivo)

Para evitar que la disparidad entre estudios vuelva a romper la biblioteca, toda nueva ingesta debe adaptarse a una única jerarquía de **4 niveles**:

```text
D:\Biblioteca_3D\
├── <XX_Estudio>\                  [modelMode: 1 (NEVER), propagation: 0]
│   ├── <Faccion_o_Campana>\       [modelMode: 1 (NEVER), propagation: 0]
│   │   ├── <Modelo_o_Unidad>\     [modelMode: 2 (ALWAYS), propagation: 1 (SUPPRESS)]
│   │   │   ├── cover.jpg          (Portada única oficial en raíz)
│   │   │   ├── config.orynt3d     (Metadatos, tags y colección blindados)
│   │   │   ├── Adv_FDM\           [modelMode: 1 (NEVER)]
│   │   │   ├── Resin_Supported\   [modelMode: 1 (NEVER)]
│   │   │   └── Supportless\       [modelMode: 1 (NEVER)]
```

### Flujo obligatorio antes de abrir Orynt3D
1. Cerrar `orynt3d.exe` completamente.
2. Descomprimir en carpeta temporal/destino y purgar basura de slicers (`.lys`, `.chitubox`, `.ctb`, `.url`, `__MACOSX`).
3. Unificar variantes de soporte (`FDM` / `Resin` / `Supportless`) dentro de una sola carpeta de modelo.
4. Asegurar `cover.jpg` / `cover.png` propio (local o vía `mmf_fetcher.py`).
5. Registrar la colección en `stlm-collections.db` si es nueva.
6. Ejecutar el blindaje incremental para generar `config.orynt3d` y actualizar `stlm-models.cache`.

---

## 4. Auditoría de *Arbiter Miniatures* (Plan Piloto `KS01`–`KS07`)

Actualmente cada Kickstarter (`KS01`–`KS07`) está consolidado en 1 sola ficha global. Tras inspeccionar el contenido real de `D:\Biblioteca_3D\02_Arbiter_Miniatures`, este es el estado para desdoblarlos en fichas individuales con su render:

| Carpeta | STLs | Subcarpetas | Imágenes | Viabilidad de Desdoble Individual |
| :--- | :---: | :---: | :---: | :--- |
| `KS03_Heroes_of_the_Realm` | 120 | 60 | 122 | **Inmediata:** Ya tiene 1 subcarpeta por mini con su `cover.jpg` dentro. |
| `KS06_The_Ork_Horde` | 84 | 31 | 67 | **Inmediata:** Ya tiene subcarpetas por unidad/mini y renders asociados. |
| `KS07_The_Dwarven_Lords` | 84 | 46 | 94 | **Inmediata:** Ya tiene subcarpetas por mini con `cover.jpg` dentro. |
| `KS01_Supportless_Monsters` | 23 | 2 | 27 | **Media:** Imágenes en `Images/`; requiere emparejar STL $\leftrightarrow$ render por nombre y agrupar variantes en subcarpetas. |
| `KS02_Desolate_Plains` | 68 | 2 | 95 | **Media:** Imágenes en `Images/`; requiere emparejar STL $\leftrightarrow$ render (y agrupar escenografía modular). |
| `KS04_05_Legion_of_the_Undead` | 128 | 4 | 171 | **Media:** Archivos divididos en `Core Set`, `Stretch Goals`, `Files`, `Renders`; requiere emparejar por nombre de unidad. |

### Próximos pasos recomendados (Piloto Arbiter)
1. **Actualizar `C:\Users\David\tools\blindar_biblioteca_orynt3d.py`** a modo incremental respetuoso (no machacar `cover`, `name`, `tags` o `collections` personalizados en `config.orynt3d` cuando ya existan).
2. **Desdoblar `KS03`, `KS06` y `KS07`** convirtiendo cada subcarpeta de miniatura en `true_model` (`modelMode: 2`, `propagation: 1`) y sus respectivas campañas en carpetas de categoría (`modelMode: 1`).
3. **Emparejar y estructurar `KS01`, `KS02` y `KS04_05`** agrupando cada monstruo/unidad con su render correspondiente en su propia subcarpeta.
4. **Validar en Orynt3D** y replicar el mismo patrón al resto de grandes campañas de otros estudios (*Lost Kingdom*, *Highlands*, *One Page Rules*, *Artisan Guild*).

---

## 5. Estado Actual de Referencia (Snapshot)

* **Modelos reales blindados en `stlm-models.cache`:** `547`
* **Modelos sin colección:** `0`
* **Scripts clave del proyecto (`C:\Users\David\tools\`):**
  * `blindar_biblioteca_orynt3d.py`: Motor de blindaje y sincronización de caché.
  * `mmf_fetcher.py`: Descarga de renders oficiales vía API de MyMiniFactory.
  * `actualizar_portadas_arbiter.py`: Descarga de portadas mensuales de Arbiter Miniatures.
  * `reubicar_creadores_extraviados.py`: Reubicación de carpetas desde `11_Otros_Creadores`.
* **Rutas de Orynt3D:**
  * Caché de modelos: `%APPDATA%\orynt3d\User Storage\stlm-models.cache`
  * Base de colecciones: `%APPDATA%\orynt3d\User Storage\stlm-collections.db`
  * Caché de portadas: `%APPDATA%\orynt3d\User Storage\Covers\orynt3dCovers`
