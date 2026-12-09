# AGENTS.md — Reglas Operativas del Proyecto Armas Modulares

Manual de coordinación técnica y de flujo de trabajo para cualquier integrante o agente de IA que colabore en `Armas_Modulares`.

---

## 1. Objetivo y arquitectura del proyecto

- **Alcance:** entorno colaborativo para **4 integrantes** diseñando armas modulares de 3 piezas (**Culata**, **Cámara** y **Cañón**) compatibles entre sí (`4 × 4 × 4 = 64` combinaciones) en **Blender 5.2**, con visor interactivo en **Three.js** (`web/index.html`).
- **Base común:** cada archivo individual parte del plátano orgánico de 72 cm dividido en 3 cortes compatibles e incrusta el panel **Navegador Arma Modular (`N > Arma`)** (`scripts/arma_navigator_ui.py`).
- **Estructura principal:**
  - `equipo/fran/arma_fran.blend` (Fran, `A01`), `equipo/aurem/arma_aurem.blend` (Aurem, `A02`), `equipo/olaia/arma_olaia.blend` (Olaia, `A03`) y `equipo/carles/arma_carles.blend` (Carles, `A04`): archivos individuales de trabajo.
  - `plantillas/template_enganches.blend`: comparativa de las 4 propuestas de enganche.
  - `plantillas/selector_master.blend`: escena maestra que vincula por *Linked Libraries* las 4 armas del equipo.
  - `web/assets/glb/`: exportaciones `.glb` (`A0X_Culata.glb`, `A0X_Camara.glb`, `A0X_Canon.glb` y enganches).
  - `web/assets/info/A0X_<nombre>.md`: ficha de cada arma. Es la **única fuente** del nombre del arma (`# Título`), su autor (`Autor: ...`) y el nombre + descripción corta de cada pieza (`## Culata: ...`, `## Cámara: ...`, `## Cañón: ...`). El visor la usa para rellenar los selectores y el panel superior; no dupliques estos nombres en `web/index.html`.
  - `scripts/`: automatización de plantillas, panel UI, validación/exportación y grabación de tutoriales.

---

## 2. Aislamiento de edición (cero conflictos en Git)

- **Propiedad estricta por carpeta:** cada integrante edita **únicamente** su propio archivo `equipo/<nombre>/arma_<nombre>.blend`, sus 3 piezas exportadas en `web/assets/glb/A0X_*.glb` y su ficha `web/assets/info/A0X_<nombre>.md`.
- **Prohibido tocar archivos ajenos:** nunca modifiques el `.blend`, los `.glb` ni el `.md` de otras personas del equipo.
- **Plantillas y escenas compartidas:** `plantillas/selector_master.blend` y `plantillas/template_enganches.blend` no deben editarse a mano salvo acuerdo explícito del equipo; cuando haga falta regenerarlas, usar `scripts/build_templates.py` y coordinar el commit.

---

## 3. Reglas geométricas de compatibilidad (innegociables)

Para garantizar que las 64 combinaciones encajen sin huecos ni saltos entre integrantes:

1. **Unidades y escala:** trabajar siempre en **metros** con `Scale = 1.0` aplicado (`Ctrl+A > Rotation & Scale`).
2. **Orientación global:** el cañón apunta siempre hacia **`+Y`** y la parte superior hacia **`+Z`**.
3. **Orígenes / pivotes exactos:**
   - `A0X_Culata`: origen `(0, 0, 0)` en el **plano de corte delantero** (donde acopla con la cámara).
   - `A0X_Camara`: origen `(0, 0, 0)` en el **plano de corte trasero**, más un `Empty` hijo llamado **`Socket_Canon`** situado exactamente en el **plano de corte delantero**.
   - `A0X_Canon`: origen `(0, 0, 0)` en el **plano de corte trasero** (se acopla sobre `Socket_Canon`).
4. **Continuidad de cortes:** conservar el radio, la posición y la normal de los dos planos de corte del plátano base (o del sistema de enganche acordado) para asegurar el encaje limpio entre cualquier Culata, Cámara y Cañón del equipo.

---

## 4. Flujo de exportación, validación y Git

- **Exportación oficial:** exportar siempre desde el botón **`Exportar mis 3 GLB (Three.js)`** del panel `N > Arma`, o ejecutando `scripts/validate_and_export.py`, para validar escala, pivotes y `Socket_Canon` y mantener intacto el estado visual (Unido/Separado) de trabajo.
- **Sincronización diaria:** hacer **`Pull`** antes de abrir Blender y **`Commit` + `Push`** al terminar la sesión.
- **Reglas de Git LFS (crítico):**
  - Mantener en Git LFS **únicamente** `*.blend`, `*.fbx`, `*.exr` y `*.hdr`.
  - **NUNCA** meter `*.glb`, `*.gltf`, `*.png`, `*.gif` ni `*.mp4` en Git LFS: si los `.glb` pasan a punteros LFS, el visor Three.js desplegado en web dejará de cargar las piezas y las previsualizaciones del `README.md` fallarán.
- **Archivos excluidos de Git:** prohibido subir backups de Blender (`*.blend1`, `*.blend2`, `*.blend@`), `__pycache__/`, fotogramas temporales (`renders/gif_frames/`), credenciales o datos personales.

---

## 5. Demos, capturas y tutoriales compartibles

- Cuando un agente genere capturas, recorridos de interfaz o vídeos explicativos para compartir con el equipo, debe aplicar la skill global **`shareable-demo-media`**:
  - Entregable principal en **MP4 Full HD `1920x1080` a `24–30 fps`** (`H.264 High`, `yuv420p`, `+faststart`) codificado con GPU (`h264_nvenc`) o `libx264`.
  - GIF HD complementario (`1280x720`, `10–12 fps`, paleta 2-pass) solo si aporta valor en `README.md` o chat y manteniendo un tamaño contenido (`<= 15 MB`).
  - Verificar resolución, fps y tamaño con `ffprobe` e inspeccionar visualmente al menos un fotograma clave antes de entregar o commitear.
