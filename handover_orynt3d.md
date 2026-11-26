# INFORME TÉCNICO DE TRASPASO: PIPELINE DE GESTIÓN 3D, ORYNT3D Y RESPALDO NAS
**Fecha de emisión:** 24 de noviembre de 2026  
**Destinatario:** Arquitecto de Sistemas / Equipo Técnico  
**Entorno Operativo:** Windows 11 / Python 3.10+ / 7-Zip CLI / Orynt3D v6 / Synology NAS (SMB)

---

## 1. Árbol Real de `D:\Biblioteca_3D` (Taxonomía Exacta)

La biblioteca se estructura en **13 categorías raíz** diseñadas para equilibrar navegación humana en explorador y jerarquía en **Orynt3D**. A continuación se documenta el árbol real a **2 niveles** obtenido mediante inspección directa del sistema de archivos:

```text
D:\Biblioteca_3D\
├── 00_Reglamentos_y_Manuales_PDF/ (Reglamentos, compendios y guías de pintura en PDF)
├── 01_Tired_World_Studio/
│   └── Hexengarde/ (Escenografía modular gótica, edificios, muros, complementos)
├── 02_Arbiter_Miniatures/
│   ├── KS01_Supportless_Monsters/
│   ├── KS02_Desolate_Plains/
│   ├── KS03_Heroes_of_the_Realm/
│   ├── KS04_05_Legion_of_the_Undead/
│   ├── KS06_The_Ork_Horde/
│   ├── KS07_The_Dwarven_Lords/
│   └── Monthly_Releases/ (Kobolds, Bugbears, Halflings y lanzamientos mensuales)
├── 03_One_Page_Rules/
│   ├── Beastmen/
│   ├── Daemons_of_Lust/
│   ├── Daemons_of_Plague/
│   ├── Daemons_of_War/
│   ├── Duchies_of_Vinci/
│   ├── Dwarf_Guilds/
│   ├── Mummified_Undead/
│   ├── Ratmen/
│   ├── Saurian_StarHost_SciFi/
│   ├── Saurians_Fantasy/
│   └── Wood_Elves/
├── 04_Titan_Forge_Miniatures/
│   ├── Badlands_Orcs/
│   ├── Midnight_Goblins/
│   ├── RPG_Mortal_Enemies_Set_03/
│   ├── Titan_Forge_-_RPG_Monsters_DnD_5e_-_Mortal_Enemies_Set_38/
│   └── Titan_Forge_RPG_Monsters_DnD_5e_Mortal_Enemies_Set_37_Ankheg,_Mephits/
├── 05_Lost_Kingdom_Miniatures/
│   ├── Cuetzpal_Empire/ (Hombres lagarto mesoamericanos)
│   ├── Kingdom_of_Mercia/ (Caballeros feudales bretonianos)
│   ├── Lost_Kingdom_-_2025-05_-_Warriors_of_the_Dark_Gods_Vol_IV/
│   ├── Lost_Kingdom_2024-07_-_Warriors_Of_The_Dark_Gods_Vol.1/
│   └── Magmhorin_Realm/ (Enanos del Caos infernales)
├── 06_Highlands_Miniatures/
│   ├── Highlands_Miniatures_Marduk_Minotaurs/
│   ├── Highlands_Miniatures_Sons_of_Marduk_January_2026_Part-1/
│   ├── Highlands_Miniatures_Sons_of_Marduk_January_2026_Part-2/
│   ├── Kingdom_of_Gallia/
│   ├── Landsknechts_of_Soltau/
│   ├── Sewer_Vermin_Doom_Flayer/
│   ├── Sewer_Vermin_Doomwheel/
│   ├── Sewer_Vermin_Poisoned_Wind_Mortar/
│   ├── Sewer_Vermin_Ratling_Cannon/
│   ├── Sewer_Vermin_Warp_Grinder/
│   ├── Spectres_Of_Transilvanya_Crypt_Ghosts/
│   ├── Spectres_Of_Transilvanya_Skeleton_Warrior_Unit/
│   ├── Sunland_Arquebusiers/
│   ├── Sunland_Fanatical_Zealots/
│   ├── Swamp_Goblins_Vol_3/
│   ├── THE_DWARF_LORD_BY_HIGHLANDS_MINIATURES/
│   ├── Transilvanya_Fallen_Realm_October_2024/
│   ├── Vermin_Reinforces_2025_02/
│   ├── Vermin_Technologies_2025_05/
│   └── Winged_Lancers/
├── 07_Vae_Victis_Miniatures/
│   ├── 2023_04_Sword_For_Hire_Humans_Vol_01/
│   ├── 2023_12_City_Watch/
│   ├── 2024_09_Gravediggers_Vol_01/
│   ├── 2024_10_Fanatics_Vol_01/
│   ├── 2024_11_Rat_Giants/
│   ├── 2025_02_Cultists/
│   ├── 2025_10_Zealous_Nuns_Vol_01/
│   └── Modular_Swords_For_Hire_Corrupted_Circus/
├── 08_Dragon_Trappers_Lodge/
│   ├── 2023_09_Dragonology_101/
│   ├── 2025_08_Throne_of_The_Serpent_Queen/
│   └── Young_Dragon-Green_Dragon_@stl_zone/
├── 09_Artisan_Guild/
│   ├── Faldorn_Hobgoblins/
│   └── Lizardmen_of_Falgor/
├── 10_Warhammer_y_Mordheim/
│   ├── AoS_Seraphon_Aggradon_Lancers/
│   ├── AoS_Vampire_Lord_40mm/
│   ├── Cities_of_Sigmar_Gunners/
│   ├── Cities_of_Sigmar_Troops/
│   ├── Ironjaws_Orruk_Ardboys/
│   ├── Mordheim - Wizards/
│   ├── Mordheim_Scenery_Clocktower/
│   ├── Mordheim_Scenery_Ruined_Guildhouse/
│   ├── Mordheim_Sisters_of_Sigmar/
│   ├── Mordheim_Witch_Hunters/
│   ├── Orruk_Brutes_Megaboss_Weirdnob/
│   ├── Underworlds_Crimson_Court/
│   ├── Underworlds_Drakskulls_Menace/
│   ├── Underworlds_Grinkraks_Looncourt/
│   ├── Underworlds_Mollogs_Mob/
│   ├── Underworlds_Plaguepack/
│   ├── Underworlds_Sepulchral_Guard/
│   ├── Underworlds_Skittershanks_Clawpack/
│   ├── Underworlds_Yltharis_Guardians/
│   ├── Underworlds_Zarbags_Gitz/
│   ├── Warcry_-_Darkoath_Savagers/
│   └── Warcry_Rotmire_Creed/
├── 11_Otros_Creadores/
│   ├── 2moronic_miniatures_-_Deepest_Dark_Elder_Brain/
│   ├── Avatars_of_War/
│   ├── Aviones_RC/
│   ├── Clay_Beast_Creations_Maggot_Fiends/
│   ├── Clay_Cyanide_Mind_Flayers/
│   ├── Crippled_God_Foundry_-_Horror_of_the_Far_Realm_10-2023/
│   ├── Day27_Nothic_-_By_AiR/
│   ├── December_Release_Magmhorin/
│   ├── Duncan_Shadow_Goblin_Bundle/
│   ├── Duncan_Shadow_Samurai_Goblins/
│   ├── Dungeon_Classics/
│   ├── Grol_Bugbear_King/
│   ├── Hexbane's_Hunters_(by_Eternal_Manufactorum)/
│   ├── Iron_Golem/
│   ├── January_24_-_Undying_Dynasties_vol1_32mm/
│   ├── January_24_-_Undying_Dynasties_vol1_Bases_and_Assets/
│   ├── Klarg_Bugbear_Chief/
│   ├── LK_-_2000_KS_-_Magmhorin_Realm/
│   ├── Lost_Kingdom_Miniatures_Infernal_Dwarves_Magmhorin_Kickstarter_Stretch/
│   ├── Manuel_Boria_Blight_Guard_Champion/
│   ├── Monstrous_Encounters_Orc_Warriors/
│   ├── Monstrous_Encounters_Starter_Army_Goblins/
│   ├── Monstrous_Encounters_Starter_Army_Undead/
│   ├── Quetzalcoatl_-_By_AiR/
│   ├── Tonatiuh_the_Coatl_Whisperer_–_3D_Print_Model/
│   ├── Turnip28/
│   └── Xbox_Girl/
└── 12_Fleshcraft_Studio/
    ├── Order_of_the_Black_Verdict_Part_2_The_Tithe/
    ├── The_Pale_Church_Part_1/
    ├── The_Pale_Church_Part_2/
    └── Whispers_of_the_Cursed_Sorrowful_Wraith/
```

---

## 2. Contratos Reales de Orynt3D y Comportamiento del Motor

### 2.1 Archivo `config.orynt3d` Real en Producción
Extraído directamente de un modelo funcional en la biblioteca (`D:\Biblioteca_3D\09_Artisan_Guild\Faldorn_Hobgoblins\Bloodtusk, King of the Hogs\config.orynt3d`):

```json
{
  "version": 6,
  "scancfg": {
    "fileMode": 0,
    "modelMode": 2,
    "ifLeaf": false,
    "filetypes": [],
    "useArchiveContents": false,
    "propagation": 1,
    "tags": {
      "include": [],
      "exclude": [],
      "clear": false
    },
    "attributes": {
      "include": [],
      "exclude": [],
      "clear": false
    }
  },
  "modelmeta": {
    "name": "Bloodtusk, King of the Hogs",
    "notes": "",
    "tags": [
      "hero",
      "presupported",
      "unsupported"
    ],
    "cover": null,
    "collections": [
      "col_ag_hobgoblins"
    ],
    "attributes": [
      {
        "key": "creator",
        "value": "Artisan Guild"
      },
      {
        "key": "faction",
        "value": "Faldorn Hobgoblins"
      },
      {
        "key": "type",
        "value": "Hero"
      }
    ]
  }
}
```

### 2.2 Muestra Real de `%APPDATA%\orynt3d\User Storage\stlm-collections.db`
Formato **NeDB / JSON-lines**. Cada registro define el identificador `_id`, nombre visible, colección padre (`parent: null` para raíces) y array de hijos (`children`):

```json
{"_id":"col_ag_hobgoblins","name":"Faldorn Hobgoblins","parent":"col_artisan","children":[],"color":"#db2777"}
{"_id":"col_ag_lizardmen","name":"Lizardmen of Falgor","parent":"col_artisan","children":[],"color":"#059669"}
{"_id":"col_aow","name":"Avatars of War","parent":"col_otros","children":[],"color":"#dc2626"}
{"_id":"col_arb_ks1","name":"KS1 - Supportless Monsters","parent":"col_arbiter","children":[],"color":"#7c3aed"}
{"_id":"col_arb_ks2","name":"KS2 - Desolate Plains","parent":"col_arbiter","children":[],"color":"#6d28d9"}
{"_id":"col_arb_ks3","name":"KS3 - Heroes of the Realm","parent":"col_arbiter","children":[],"color":"#8b5cf6"}
{"_id":"col_arb_ks45","name":"KS4/5 - Legion of the Undead","parent":"col_arbiter","children":[],"color":"#5b21b6"}
{"_id":"col_arb_ks6","name":"KS6 - The Ork Horde","parent":"col_arbiter","children":[],"color":"#4c1d95"}
{"_id":"col_arb_ks7","name":"KS7 - The Dwarven Lords","parent":"col_arbiter","children":[],"color":"#6b21a8"}
{"_id":"col_arb_releases","name":"Monthly Releases (Kobolds, Bugbears, Halflings)","parent":"col_arbiter","children":[],"color":"#a855f7"}
{"_id":"col_arbiter","name":"Arbiter Miniatures","parent":null,"children":["col_arb_ks1","col_arb_ks2","col_arb_ks3","col_arb_ks45","col_arb_ks6","col_arb_ks7","col_arb_releases"],"color":"#8b5cf6"}
{"_id":"col_artisan","name":"Artisan Guild","parent":null,"children":["col_ag_hobgoblins","col_ag_lizardmen"],"color":"#ec4899"}
{"_id":"col_aviones","name":"Modelismo & Aviones RC","parent":"col_otros","children":[],"color":"#0284c7"}
{"_id":"col_dtl","name":"Dragon Trappers Lodge","parent":null,"children":["col_dtl_trappers"],"color":"#14b8a6"}
{"_id":"col_dtl_trappers","name":"Trappers & Dinosaurs","parent":"col_dtl","children":[],"color":"#0f766e"}
{"_id":"col_dungeon_classics","name":"Dungeon Classics - Lost Mines of Phandelver","parent":"col_otros","children":[],"color":"#d97706"}
{"_id":"col_fc_black_verdict","name":"Order of the Black Verdict","parent":"col_fleshcraft","children":[],"color":"#334155"}
{"_id":"col_fc_pale_church","name":"The Pale Church","parent":"col_fleshcraft","children":[],"color":"#475569"}
{"_id":"col_fleshcraft","name":"Fleshcraft Studio","parent":null,"children":["col_fc_pale_church","col_fc_black_verdict"],"color":"#64748b"}
{"_id":"col_highlands","name":"Highlands Miniatures","parent":null,"children":["col_highlands_marduk","col_highlands_goblins","col_highlands_dwarfs"],"color":"#f59e0b"}
```

### 2.3 Ingeniería Inversa de Orynt3D (`app.asar`) y Bugs Críticos Resueltos

Tras descompilar el bundle Electron de Orynt3D (`resources/app.asar`, funciones `ln`, `un`, `hn`, `mt`, `Va`), se mapearon las enumeraciones internas que rigen el motor de indexación:

1. **Mapeo de Enumeraciones:**
   - `modelMode`: `0 = INHERIT`, `1 = NEVER`, `2 = ALWAYS`.
   - `propagation`: `0 = PROPAGATE`, `1 = SUPPRESS`.
   - `fileMode`: `0 = HERE`, `1 = LAZY`.

2. **Causa del desastre en reescaneos previos:**
   - Por defecto, Orynt3D asume `modelMode: 0` (`INHERIT`) y `propagation: 0` (`PROPAGATE`).
   - Al pulsar *"Scan"* o *"Re-scan"* desde la UI, el escáner se internaba recursivamente en carpetas como `Base/`, `Supported/`, `Unsupported/`, `Kit I/`, `28mm/` o `Thin Supports/`.
   - Al contener archivos `.stl`, las convertía automáticamente en **tarjetas de modelo independientes**, vaciando `tags: []` y `collections: []`. La biblioteca explotó a 4.390 modelos fragmentados y más de 2.000 huérfanos.

3. **Arquitectura de Blindaje Permanente:**
   - **En la carpeta raíz del modelo real (513 modelos):**
     `"modelMode": 2` (*ALWAYS*) + `"propagation": 1` (*SUPPRESS*).
   - **En todas las subcarpetas internas (soportes, peanas, kits):**
     `"modelMode": 1` (*NEVER*) + `"propagation": 0`.
   - **En carpetas contenedoras de autor/facciones (`03_One_Page_Rules`, etc.):**
     `"modelMode": 1` (*NEVER*) + `"propagation": 0`.
   - *Resultado:* Orynt3D no vuelve a fragmentar ningún modelo y absorbe todos los STL hijos en la ficha madre.

4. **Detección de Portada (`cover.jpg` / `cover.png`):**
   - Si en `config.orynt3d` se fija `"cover": null`, el escáner local de Orynt3D busca en orden de precedencia: `cover.jpg`, `cover.png`, `0SQ *.png` o el primer archivo gráfico encontrado en la raíz de la carpeta.
   - **Bug evitado:** Si se inyecta una ruta absoluta (`"cover": "D:/..."`), Orynt3D suele fallar en la decodificación de URI en Windows o quedar desincronizado si la caché de miniaturas no se reconstruye. Dejar `"cover": null` y colocar el archivo físico `cover.jpg` o `cover.png` en la raíz es la convención más robusta.

5. **Ciclo de Refresco de Caché:**
   - Orynt3D mantiene la base de datos `stlm-models.cache` en memoria. **Nunca debe editarse el archivo `.cache` mientras el proceso `orynt3d.exe` esté activo**, ya que al cerrarse sobreescribe el archivo con su estado en RAM.
   - El script maestro actualiza tanto el `config.orynt3d` en disco como el `stlm-models.cache` en frío (proceso cerrado).

---

## 3. Flujo de Extracción, Purga y Renombrado

### 3.1 Motor de Descompresión
Se utiliza **7-Zip Standalone CLI** (`C:\Users\David\tools\7zip_full\7z.exe`) invocado mediante `subprocess` en Python:
- **Formatos soportados:** `.zip`, `.7z`, `.rar`, multiparte estándar (`.part01.rar`, `.part02.rar`), divisiones `.7z.001` y `.zip` segmentado (`.z01`, `.z02`).
- **Verificación previa:** Antes de extraer, se ejecuta `7z l <archivo>` para verificar que el paquete esté íntegro y que el proceso de descarga haya cerrado el descriptor de archivo.

### 3.2 Lista de Purga Inmediata (Archivos Basura)
Tras cada extracción se ejecuta un barrido recursivo que elimina estrictamente:
- **Archivos de proyecto de Slicer:** `.lys` (Lychee Slicer), `.chitubox`, `.ctb`, `.phz`, `.cws`, `.goo`.
- **Archivos de acceso directo y enlaces web:** `.url`, `.lnk`, `t.me_*`, archivos promocionales `.txt` de canales de terceros.
- **Archivos macOS:** Carpetas `__MACOSX` y archivos `.DS_Store`.

### 3.3 Reglas Especiales por Estudio
- **Artisan Guild:** Las entregas vienen estructuradas con una carpeta `0Render/Square/` y `0Render/Rectangular/`. Las subunidades (`Faldorn Hobgoblin A`, `B`, etc.) contienen subcarpetas `Kit 1`, `Kit 2`. El pipeline copia la imagen específica `0SQ Unit A.png` a `cover.png` de la unidad, purga los `config.orynt3d` anidados en los Kits y fusiona el modelo en una sola tarjeta.
- **Arbiter Miniatures:** Contiene colecciones Kickstarter masivas (`KS01` a `KS07`) con cientos de miniaturas supportless. En lugar de generar 800 tarjetas individuales sin foto, se agrupan en tarjetas maestras de campaña con su render de Kickstarter como `cover.jpg`.
- **One Page Rules:** Se limpian los prefijos redundantes y se clasifican en subdirectorios temáticos por facción (`Beastmen`, `Saurians_Fantasy`, `Ratmen`, etc.), limpiando tags y preservando variantes presoporte y sin soporte.
- **Titan Forge:** Se diferencian claramente las líneas de ejército (`Badlands_Orcs`, `Midnight_Goblins`) de los packs unitarios de monstruos RPG (`Mortal_Enemies_Set_03`, `Set_38`).

### 3.4 Normalización de Nombres y Elección de `cover.jpg`
- **Limpieza de nombres:** Regex que elimina automáticamente menciones de uploaders (`PlanetSTL`, `@tridrob`), estados de soporte (`PS`, `US`, `presupported`, `unsupported`, `(PS)`, `(US)`), fechas de release y marcas de agua.
- **Tratamiento de subcomponentes:** Si una carpeta se llama `Kit 1`, `Kit II`, `Pose 1` o `Base`, el modelo padre resuelve el nombre canónico (`Nombre_Modelo (Kit 1)`).
- **Selección de Portada:**
  1. Si existe imagen cuadrada de render (`0SQ *.png`, `*render*.png`), se copia como `cover.png`.
  2. Si no hay render en el paquete, el pipeline invoca `mmf_fetcher.py`, que consulta la API oficial de **MyMiniFactory** mediante la clave de usuario y descarga el render oficial de la ficha del modelo.

---

## 4. Backup al NAS (`Z:\`) y Casos Borde Resueltos

### 4.1 Estrategia de Respaldo a `\\192.168.0.61\Disco 2\Backup_Impresiones_3D\`
Los scripts `watcher_descargas_3d.py` y `backup_y_limpiar_descargas.py` gestionan la transferencia a la unidad montada `Z:\Backup_Impresiones_3D`:
1. **Copia por Chunks:** Se utiliza `copy_file_chunked` con búferes de lectura/escritura de **8 MB** (`shutil.copystat` para metadatos de fecha), evitando cuellos de botella en memoria RAM y caídas por timeout de SMB.
2. **Verificación Multifase antes del Borrado:**
   - **Fase 1 (Tamaño):** `os.path.getsize(src) == os.path.getsize(dst)`.
   - **Fase 2A (Archivos <= 200 MB):** Cálculo de Hash **MD5 completo** en ambos extremos.
   - **Fase 2B (Archivos > 200 MB):** Hash por muestras representativas de **48 MB** (16 MB del inicio, 16 MB del bloque central exacto y 16 MB del final del archivo). Permite verificar gigabytes en menos de 1 segundo sobre SMB sin saturar la red local.
3. **Regla de Cero Pérdidas:** El archivo local en `C:\` **NUNCA** se borra si la verificación de integridad en el NAS devuelve fallo o si la unidad `Z:\` no responde.

### 4.2 Casos Borde y Soluciones Implementadas

| Caso Borde | Causa Técnica | Solución Implementada en el Pipeline |
| :--- | :--- | :--- |
| **Archivos Comprimidos Anidados** | Muchos creadores empaquetan `.zip` o `.rar` individuales dentro del archivo principal (ej. *Avatars of War*, *Fleshcraft*). | Función `unpack_nested_archives()` con bucle de extracción multipase (hasta 5 iteraciones). Detecta cualquier `.zip`/`.rar`/`.7z` interno, lo extrae en su subcarpeta correspondiente y borra el contenedor interno de inmediato. |
| **Rutas Largas de Windows (`MAX_PATH`)** | Al descomprimir jerarquías profundas de piezas modulares, la ruta superaba los 260 caracteres, provocando errores `WinError 3` o `FileNotFoundError`. | (1) Uso de `7z.exe` que opera nativamente con la API Unicode de Windows sin límite `MAX_PATH`.<br>(2) En Python se aplica prefijo `\\?\` si es necesario y se aplanan carpetas intermedias redundantes (`Release/Release/Model` -> `Model`). |
| **Cortes y Standby en SMB (Synology NAS)** | El Synology suspende los discos duros mecánicos por inactividad. Al iniciar una copia inmediata, Windows arrojaba desconexión temporal de red. | Implementado búfer de retención local (`D:\Backup_Impresiones_3D_Pendiente_NAS`) en caso de que `Z:\` no esté accesible de inmediato, junto con reintentos y tolerancia a latencia de giro (*spin-up*). |
| **Descargas Activas Interrumpidas** | Intentar descomprimir un archivo que el navegador o cliente aún estaba escribiendo (`.part`, `.crdownload`, `.tmp`). | Función `get_active_download_prefixes()`: si existe cualquier parte con extensión temporal, todo el lote asociado queda bloqueado y se comprueba que el `mtime` sea mayor a 10 segundos antes de procesar. |
| **Duplicación de Carpetas y Configs Huérfanos** | Algunos zips incluían la carpeta raíz duplicada (ej. `Faldorn Hobgoblins/Faldorn Hobgoblins`). | Funciones de aplanado de carpetas redundantes y script `clean_nested_configs()` para erradicar cualquier archivo de metadatos residual fuera de la raíz del modelo. |

---

## 5. Resumen de Herramientas y Scripts Clave en Producción

- **`C:\Users\David\tools\blindar_biblioteca_orynt3d.py`**: Motor de blindaje nativo de Orynt3D. Fija `modelMode: 2` en modelos reales y `modelMode: 1` en subcarpetas, garantizando inmunidad a reescaneos.
- **`C:\Users\David\tools\watcher_descargas_3d.py`**: Demonio automatizado que monitoriza descargas completadas, descomprime en `D:\`, purga basura, copia y verifica en NAS `Z:\` y libera espacio en `C:\`.
- **`C:\Users\David\tools\mmf_fetcher.py`**: Integración con la API de MyMiniFactory para recuperación de portadas de alta calidad ausentes.
- **`C:\Users\David\tools\descomprimir_anidados_y_limpiar.py`**: Procesador recursivo de archivos anidados y eliminador de basura de slicer.

---

## 6. Actualización de Seguridad e Incrementalidad (25/11/2026)

- **`blindar_biblioteca_orynt3d.py` ahora es incremental por defecto:**
  - Comprueba mediante `tasklist` si `Orynt3D.exe` está abierto y **aborta** antes de tocar archivos o caché.
  - Crea automáticamente una copia de seguridad en `C:\Users\David\tools\backups_orynt3d\<timestamp>\` antes de cada escritura y escribe de forma atómica (`.tmp` + `os.replace()`).
  - Conserva `_id`, `cover`, `name`, `notes`, `tags`, `collections` y `attributes` existentes tanto de `stlm-models.cache` como de `config.orynt3d`.
  - Soporta `--dry-run` (simulación sin escritura) y `--reset` (solo si se quiere recalcular todo desde cero).
- **`stlm-collections.db`:** Añadida la colección `col_fc_whispers` (*Whispers of the Cursed*) bajo `col_fleshcraft` (`0` colecciones faltantes sobre los 554 modelos actuales).
