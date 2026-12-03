# Armas Modulares — Proyecto Colaborativo (Blender + Three.js)

Entorno de trabajo compartido para **4 integrantes** diseñando armas modulares de 3 piezas (**Culata**, **Cámara** y **Cañón**) compatibles entre sí (`4 × 4 × 4 = 64` combinaciones) en **Blender 5.2**, con visor interactivo en **Three.js**.

Cada archivo individual parte de un **plátano base dividido en 3 partes** compatibles e incrusta el panel **Navegador Arma Modular (`N > Arma`)** para saltar entre módulos, esculpir y unir o separar el conjunto con un clic.

![Tutorial interfaz N > Arma](renders/tutorial_interfaz_arma.gif)

- [Ver o descargar el videotutorial en Full HD 1080p (MP4)](renders/tutorial_interfaz_arma_1080p.mp4)
- [Consultar las reglas del proyecto y de agentes (AGENTS.md)](AGENTS.md)

---

## 1. Vista previa de la base y las plantillas

| Plátano base unido | Plátano separado (3 cortes) |
| :---: | :---: |
| ![Plátano unido](renders/03_platano_unido.png) | ![Plátano separado](renders/04_platano_separado.png) |

| Las 4 propuestas de enganche | Escena maestra vinculada |
| :---: | :---: |
| ![Cuatro enganches](renders/01_cuatro_enganches.png) | ![Selector maestro](renders/02_selector_master_blender.png) |

---

## 2. Inicio rápido (Día 1 para cada integrante)

1. **Instala las herramientas:**
   - **Blender 5.2** (versión oficial común para todo el equipo).
   - **GitHub Desktop** (incluye **Git LFS** para descargar correctamente los archivos `.blend`).
2. **Clona el repositorio:** abre GitHub Desktop, clona `Afksauri/armas-modulares` y confirma que descarga los `.blend` reales (no archivos de 1 KB).
3. **Asigna tu carpeta individual:**
   - `equipo/fran/arma_fran.blend` -> Fran (`A01_*`)
   - `equipo/aurem/arma_aurem.blend` -> Aurem (`A02_*`)
   - `equipo/olaia/arma_olaia.blend` -> Olaia (`A03_*`)
   - `equipo/carles/arma_carles.blend` -> Carles (`A04_*`)
4. **Abre tu `.blend` en Blender 5.2:** cuando Blender pregunte si quieres permitir la ejecución de scripts incrustados (`arma_navigator_ui.py`), pulsa **Allow Execution** y presiona **`N`** en el visor 3D para abrir la pestaña **`Arma`**.

---

## 3. Cómo funciona el panel `N > Arma` (8 pasos)

1. **Vista inicial (UNIDA):** tu archivo arranca con las 3 piezas del plátano ensambladas.
2. **SEPARAR / UNIR:** separa las 3 piezas `9,5 cm` para ver y esculpir los planos de corte, o vuelve a unirlas en su posición exacta de montaje.
3. **1. Culata / 2. Cámara / 3. Cañón:** salta directamente a cada módulo centrando automáticamente la cámara y el punto de órbita.
4. **Aislar (icono ojo) y Sculpt rápido (icono pincel):** oculta el resto de piezas con un clic o entra directo a **Sculpt Mode** con simetría en X activada.
5. **Ver Arma Completa (3 Partes):** muestra de nuevo los tres módulos y reencuadra el conjunto.
6. **Exportar mis 3 GLB (Three.js):** exporta `A0X_Culata.glb`, `A0X_Camara.glb` y `A0X_Canon.glb` en `web/assets/glb/` con pivotes limpios en `(0, 0, 0)`, conservando intacta tu vista actual.

---

## 4. Estructura del repositorio (Cero conflictos en Git)

- `equipo/fran/arma_fran.blend`, `equipo/aurem/arma_aurem.blend`, `equipo/olaia/arma_olaia.blend` y `equipo/carles/arma_carles.blend`: cada integrante edita **únicamente su propia carpeta**.
- `plantillas/template_enganches.blend`: contiene las **4 propuestas de sistemas de enganche** modeladas a escala real para comparar y decidir en equipo.
- `plantillas/selector_master.blend`: escena ensambladora que vincula (*Linked Libraries*) los 4 archivos del equipo.
- `scripts/arma_navigator_ui.py`: panel lateral `N > Arma` incrustado en cada `.blend`.
- `scripts/build_templates.py`: regenera plantillas, enganches, archivos base y escena maestra.
- `scripts/validate_and_export.py`: valida escala, pivotes y `Socket_Canon` antes de exportar los `.glb`.
- `web/index.html` y `web/assets/glb/`: selector web interactivo en Three.js.
- `AGENTS.md`: manual completo de reglas técnicas, flujo Git y uso con agentes de IA.

---

## 5. Flujo diario con GitHub Desktop

1. **Antes de abrir Blender:** pulsa **Fetch origin -> Pull origin** en GitHub Desktop.
2. **Edita solo tu archivo:** `equipo/<tu_nombre>/arma_<tu_nombre>.blend`.
3. **Exporta tus módulos:** pulsa **Exportar mis 3 GLB (Three.js)** en el panel `N > Arma` (o ejecuta `scripts/validate_and_export.py`).
4. **Al terminar:** revisa en GitHub Desktop que solo cambiaron tu `.blend` y tus tres `.glb`, escribe un resumen corto, pulsa **Commit to main** y **Push origin**.

---

## 6. Reglas técnicas de compatibilidad

- **Unidades:** metros (`Scale = 1.0` aplicado con `Ctrl+A > Rotation & Scale`).
- **Orientación:** cañón apuntando hacia **`+Y`**, arriba **`+Z`**.
- **Orígenes (Pivotes):**
  - `A0X_Culata`: origen `(0, 0, 0)` en el corte delantero (unión con la cámara).
  - `A0X_Camara`: origen `(0, 0, 0)` en el corte trasero + `Empty` hijo **`Socket_Canon`** en el corte delantero.
  - `A0X_Canon`: origen `(0, 0, 0)` en el corte trasero (unión con `Socket_Canon`).

*(Toda la normativa ampliada de colaboración y automatización vive en [AGENTS.md](AGENTS.md)).*

---

## 7. Cómo abrir el visor web Three.js en local

Desde la carpeta `web/`, levanta un servidor HTTP local:

```powershell
python -m http.server 8080
```

Y abre `http://localhost:8080` en tu navegador.
