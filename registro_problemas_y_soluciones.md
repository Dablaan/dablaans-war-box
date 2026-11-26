# Registro Completo de Problemas, Causas Raíz y Soluciones

Este documento recoge de forma honesta y ordenada **todos los problemas técnicos y operativos** que hemos encontrado durante las sesiones de búsqueda, descarga y organización de miniaturas 3D desde Telegram, **por qué ocurrían** y **cómo se resolvieron** (o si siguen requiriendo atención en la futura arquitectura `3d-pipeline`).

---

## Resumen de Estado

| Estado | Significado | Cantidad |
| :--- | :--- | :---: |
| ✅ **Resuelto** | Corregido en código o resuelto definitivamente en disco. | 7 |
| ⚠️ **Mitigado** | Solucionado manualmente para esta tanda, pero el diseño actual aún puede sufrirlo si no se refactoriza en `3d-pipeline`. | 4 |

---

## Listado Detallado (Uno por Uno)

### 1. Corrupción de archivos descargados en paralelo (`fast_telethon_helper.py`)
* **Estado:** ✅ Resuelto
* **Qué pasaba:**  
  Archivos grandes descargados con varios hilos paralelos (por ejemplo, *Artisan Guild - Lizardmen of Falgor's Swamp* o *Clay Cyanide - Mind Flayers*) llegaban truncados o fallaban la comprobación de integridad en WinRAR/7-Zip.
* **Por qué pasaba:**  
  En `fast_telethon_helper.py`, los 4 workers asíncronos ejecutaban `f_out.seek(offset)` y `f_out.write(res.bytes)` fuera del bloqueo `async with lock:`. Un worker cambiaba el puntero del archivo mediante `seek()` justo antes de que otro worker hiciera `write()`, mezclando bloques en posiciones incorrectas.
* **Cómo se solucionó:**  
  Se movieron tanto `f_out.seek(offset)` como `f_out.write(res.bytes)` dentro del bloque `async with lock:`. Tras el cambio, las descargas alcanzaron 10–15 MB/s con cero errores de CRC.

---

### 2. Sobreescritura de archivos multipartes en Telegram con el mismo nombre
* **Estado:** ⚠️ Mitigado (resuelto por configuración manual en cola)
* **Qué pasaba:**  
  En colecciones divididas en varios volúmenes (como *Dungeon Classics: Lost Mines of Phandelver* en 7 partes o *Clay Cyanide: Mind Flayers* en 2 partes), solo quedaba en disco la última parte descargada (`.part7` o `.part2`), impidiendo descomprimir el paquete completo.
* **Por qué pasaba:**  
  Muchos canales de Telegram suben todas las partes de un RAR multiparte usando exactamente el mismo nombre de fichero adjunto (sin `.part1`, `.part2`, etc. en el metadato `file.name`). Como `orquestador_descargas.py` guardaba cada descarga usando ese nombre original, cada volumen sobreescribía al anterior.
* **Cómo se solucionó:**  
  Se añadió soporte para el campo `custom_filename` en `cola_descargas.json` y `orquestador_descargas.py`, forzando nombres explícitos (`.part1.rar`, `.part2.rar`, etc.). En los archivos que ya estaban a medias se renombró el volumen existente, se re-descargaron los volúmenes previos y se verificó la cadena con WinRAR (`rar.exe`).  
  *(En `3d-pipeline` conviene automatizar la detección de volúmenes multipartes sin depender de añadir `custom_filename` a mano).*

---

### 3. Bucle infinito de reintentos ante descargas fallidas
* **Estado:** ✅ Resuelto
* **Qué pasaba:**  
  Cuando un ítem fallaba y quedaba marcado con `ERROR_DOWNLOAD`, el orquestador volvía a cogerlo una y otra vez en bucle infinito.
* **Por qué pasaba:**  
  La condición de búsqueda de la siguiente tarea en `orquestador_descargas.py` comprobaba `item.get("status") != "COMPLETADO"` en lugar de filtrar únicamente las pendientes.
* **Cómo se solucionó:**  
  Se cambió la condición del bucle en `orquestador_descargas.py` a `if item.get("status") == "PENDIENTE":`.

---

### 4. Descarga de fotos de portada (80–160 KB) en lugar de los archivos comprimidos
* **Estado:** ⚠️ Mitigado (corregido en cola; falta validación estricta en código)
* **Qué pasaba:**  
  En la tanda de *Highlands Miniatures* (*Sons of Ymir* y *Sunland*), varios archivos descargados en `descargas/` ocupaban entre 22 KB y 164 KB. Al inspeccionar sus primeros bytes (`JFIF`), eran imágenes JPEG guardadas con extensión `.rar` o `.zip`.
* **Por qué pasaba:**  
  1. En Telegram, los canales publican la foto/render en un mensaje y el archivo `.rar`/`.zip` en el mensaje contiguo (ID adyacente), o bien se arrastró un `message_id` incorrecto al inyectar la lista (ej. `571694` en lugar de `156940`).
  2. `orquestador_descargas.py`, cuando recibe un `message_id`, descarga el adjunto sin verificar previamente que sea un `m.document` (no una `m.photo`) ni validar que el tamaño real coincida con el `size_mb` esperado.
* **Cómo se solucionó:**  
  Se eliminaron las fotos erróneas (< 1 MB) de `descargas/`, se consultaron directamente los canales para obtener los `message_id` reales de los documentos (`156940–156947`, `156855`, `338396–338397`, `544214`, `384347`) y se volvieron a descargar íntegros.

---

### 5. Pérdida de tareas inyectadas en `cola_descargas.json` mientras el orquestador está corriendo
* **Estado:** ⚠️ Mitigado (riesgo arquitectónico pendiente para `3d-pipeline`)
* **Qué pasaba:**  
  Al añadir los 7 paquetes de *Skaven / Sewer Vermin* a `cola_descargas.json` mientras `orquestador_descargas.py` estaba descargando otro archivo grande, cuando ese archivo terminó, los 7 paquetes recién añadidos desaparecieron de `cola_descargas.json`.
* **Por qué pasaba:**  
  `orquestador_descargas.py` carga `cola_descargas.json` en su variable `queue` en memoria al principio de la iteración. Si otro script modifica el archivo JSON en disco mientras el archivo actual está descargándose (lo cual puede tardar minutos), al terminar la descarga el orquestador ejecuta `json.dump(queue, f)` con su lista vieja en memoria, machacando las inserciones externas.
* **Cómo se solucionó:**  
  Se detectó el problema al auditar la cola tras finalizar el proceso, se re-inyectaron los paquetes Skaven con el orquestador limpio y se descargaron completos. *(En `3d-pipeline` debe sustituirse el JSON compartido por SQLite o bloqueo atómico + recarga antes de guardar).*

---

### 6. Archivos `.part` huérfanos y de "0 bytes" visibles durante la descarga
* **Estado:** ✅ Resuelto / Comportamiento explicado
* **Qué pasaba:**  
  1. Al detener descargas de golpe (corte nocturno o cierre accidental), quedaban ficheros `.part` a medias en `descargas/`.
  2. Durante descargas activas, Windows mostraba el `.part` con `0 bytes` en `Get-ChildItem` pese a llevar más de 1 GB descargado.
* **Por qué pasaba:**  
  `fast_telethon_helper.py` pre-asigna el tamaño buscando el final del fichero (`seek(file_size - 1)`), y Windows no siempre refleja el tamaño asignado/escrito en el listado del directorio hasta que el descriptor de archivo se cierra o vacía búferes. Además, si el proceso se mata con `Stop-Process` o reinicio, no llega al bloque que limpia o renombra el `.part`.
* **Cómo se solucionó:**  
  Se purgaron manualmente los `.part` huérfanos (`Remove-Item "descargas\*.part"`) antes de reanudar la cola tras cada interrupción, y `fast_telethon_helper.py` elimina el `.part` automáticamente cuando detecta un fallo controlado.

---

### 7. Desmontaje de la unidad `E:\` y desconexión del NAS (`Z:\`) tras reinicios
* **Estado:** ✅ Resuelto (para `E:\`) / ⚠️ Dependiente de red (para `Z:\`)
* **Qué pasaba:**  
  Tras reinicios del equipo, los comandos en consola fallaban con `e:\Impresiones 3D: no such directory`, y la unidad de red `Z:\` (`\\192.168.0.61\Disco 2`) quedaba inaccesible (`No disponible`).
* **Por qué pasaba:**  
  `E:` es una unidad virtual creada con `subst E: "C:\Users\David\Desktop"`, que Windows elimina al reiniciar. Por su parte, el NAS no respondía por red tras el apagado nocturno.
* **Cómo se solucionó:**  
  Se re-montó `E:` ejecutando `subst` mediante un workflow con directorio de trabajo en `C:\Users\David\Desktop\Impresiones 3D`. Para el NAS, se añadió en `watcher_descargas_3d.py` un respaldo alternativo en `D:\Backup_Impresiones_3D_Pendiente_NAS` si `Z:\` no está disponible (aunque luego el watcher se detuvo por decisión tuya).

---

### 8. Límites de Telegram: `FloodWaitError`, `FileReferenceExpiredError` y Datacenters (DC)
* **Estado:** ✅ Resuelto
* **Qué pasaba:**  
  Cortes por exceso de peticiones consecutivas, caducidad de enlaces internos en colas de varias horas, y descargas muy lentas cuando el archivo estaba en un DC distinto al de la sesión principal.
* **Por qué pasaba:**  
  Reglas anti-flood de la API MTProto, expiración temporal de los tokens `file_reference` de Telegram y arquitectura distribuida por datacenters.
* **Cómo se solucionó:**  
  * `FloodWaitError`: espera automática de `e.seconds + 2` segundos.
  * `FileReferenceExpiredError`: re-consulta del mensaje con `client.get_messages(...)` para obtener una referencia fresca.
  * DCs y velocidad: uso de `utils.get_input_location(location)` + `_borrow_exported_sender(dc_id)` en 4 workers y aceleración C mediante `cryptg`.

---

### 9. Paquete incompleto de armas Skaven (*Mortero de Viento Envenenado*)
* **Estado:** ✅ Resuelto
* **Qué pasaba:**  
  Faltaban los morteros y armas pesadas de Skaven (*Highlands Miniatures*) en tu biblioteca, aunque ya figuraba descargado un pack de tecnología Skaven.
* **Por qué pasaba:**  
  Lo que había en biblioteca era `Vermin_Technologies_2025_05` (Mayo 2025: cañón, ingeniero, globadiers y mosqueteros). El mortero, la gatling, la tuneladora y la rueda de muerte salieron al mes siguiente en `Vermin_Mastery` (Junio 2025).
* **Cómo se solucionó:**  
  Se localizó y descargó completo `Highlands Miniatures - 2025 June - Vermin Mastery` (Partes 1 y 2) en `descargas/`.

---

### 10. Confusión operativa entre `C:\` / `D:\` y control del Watcher
* **Estado:** ✅ Resuelto
* **Qué pasaba:**  
  1. El watcher (`watcher_descargas_3d.py`) descomprimía y borraba automáticamente los archivos de `C:\descargas`, chocando con tu decisión de gestionar el post-procesado con otro agente.
  2. Hubo una indicación temporal de mover descargas a `D:\` que inmediatamente corregiste: las descargas comprimidas van en `C:\` y lo descomprimido va en `D:\`.
* **Por qué pasaba:**  
  Automatización previa activa en segundo plano y cambio de flujo operativo.
* **Cómo se solucionó:**  
  Se detuvo `watcher_descargas_3d.py` por completo, se canceló el script de migración a `D:\` antes de que moviera ningún archivo y se restauró `orquestador_descargas.py` apuntando a `C:\Users\David\Desktop\Impresiones 3D\descargas` (manteniendo el corte de seguridad en 20 GB libres).

---

### 11. Fallos menores de entorno en Windows (PowerShell, `venv` y nombres de fichero)
* **Estado:** ✅ Resuelto
* **Qué pasaba:**  
  * Ejecutar `python` a secas fallaba con `ModuleNotFoundError: No module named 'telethon'`.
  * Comandos inline `python -c "..."` con comillas complejas daban errores de parser en PowerShell.
  * Caracteres prohibidos en NTFS en nombres de Telegram podían romper la creación de ficheros.
* **Por qué pasaba:**  
  Las dependencias están instaladas únicamente en el entorno virtual `.\venv\Scripts\python.exe`, PowerShell interpreta comillas y variables `$` dentro de cadenas dobles, y Windows prohíbe `\ / : * ? " < > |`.
* **Cómo se solucionó:**  
  Uso constante de `.\venv\Scripts\python.exe`, creación de scripts `.py` auxiliares en lugar de comandos inline complejos, y sanitización de nombres mediante regex en el orquestador.
