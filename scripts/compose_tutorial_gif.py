"""
Compone el videotutorial explicativo de la interfaz N > Arma:
  1. Detecta automaticamente las cajas exactas de los 9 botones a partir de cal/*.png.
  2. Dibuja un cursor vectorial suave, ondas de clic y resaltado sobre el boton pulsado.
  3. Superpone tarjeta editorial paso a paso, toast de exportacion y barra de progreso.
  4. Codifica MP4 Full HD (1920x1080 H.264 GPU/CPU) y GIF HD (1280x720) via la skill shareable-demo-media.
"""

import glob
import json
import os
import shutil
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FRAMES_DIR = os.path.join(ROOT, "renders", "gif_frames")
COMPOSED_DIR = os.path.join(FRAMES_DIR, "composed")
OUT_MP4_1080 = os.path.join(ROOT, "renders", "tutorial_interfaz_arma_1080p.mp4")
OUT_MP4 = os.path.join(ROOT, "renders", "tutorial_interfaz_arma.mp4")
OUT_GIF = os.path.join(ROOT, "renders", "tutorial_interfaz_arma.gif")
SHAREABLE_ENCODER = os.path.join(
    os.path.expanduser("~"),
    ".gemini",
    "config",
    "skills",
    "shareable-demo-media",
    "scripts",
    "encode_shareable_media.py",
)

FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_REG = r"C:\Windows\Fonts\segoeui.ttf"


def _blue_mask(arr_rgb, roi):
    x0, y0, x1, y1 = roi
    sub = arr_rgb[y0:y1, x0:x1].astype(np.int32)
    r, g, b = sub[:, :, 0], sub[:, :, 1], sub[:, :, 2]
    mask = np.zeros(arr_rgb.shape[:2], dtype=bool)
    mask[y0:y1, x0:x1] = (b > 130) & ((b - r) > 35) & ((b - g) > 15)
    return mask


def _bbox_from_mask(mask, label):
    ys = np.where(mask.sum(axis=1) >= 8)[0]
    if len(ys) == 0:
        raise RuntimeError(f"No se detectaron pixeles azules para el boton '{label}'")
    # Agrupar filas contiguas (tolerancia de 2 px) y elegir el bloque mas alto
    groups = []
    start = ys[0]
    prev = ys[0]
    for y in ys[1:]:
        if y - prev <= 2:
            prev = y
        else:
            groups.append((start, prev))
            start = prev = y
    groups.append((start, prev))
    y0, y1 = max(groups, key=lambda g: g[1] - g[0])

    xs = np.where(mask[y0 : y1 + 1].sum(axis=0) >= 3)[0]
    if len(xs) == 0:
        raise RuntimeError(f"Sin rango horizontal para '{label}'")
    x0, x1 = int(xs.min()), int(xs.max())
    return (x0, int(y0), x1, int(y1))


def detect_buttons(meta, img_w, img_h):
    ui = meta["ui_region"]
    sx = img_w / meta["width"]
    sy = img_h / meta["height"]
    roi = (
        max(0, int(round(ui["x0"] * sx))),
        max(0, int(round(ui["y0"] * sy))),
        min(img_w, int(round(ui["x1"] * sx))),
        min(img_h, int(round(ui["y1"] * sy))),
    )
    cal_dir = meta["calibration_dir"]

    def load_arr(name):
        return np.array(Image.open(os.path.join(cal_dir, name)).convert("RGB"))

    m_unir = _blue_mask(load_arr("cal_unir.png"), roi)
    m_sep = _blue_mask(load_arr("cal_sep.png"), roi)
    arr_culata = load_arr("cal_culata.png")
    m_cul = _blue_mask(arr_culata, roi) & (~m_unir)
    m_cam = _blue_mask(load_arr("cal_camara.png"), roi) & (~m_unir)
    m_can = _blue_mask(load_arr("cal_canon.png"), roi) & (~m_unir)

    b_unir = _bbox_from_mask(m_unir, "UNIR")
    b_sep = _bbox_from_mask(m_sep, "SEPARAR")
    b_cul = _bbox_from_mask(m_cul, "culata")
    b_cam = _bbox_from_mask(m_cam, "camara")
    b_can = _bbox_from_mask(m_can, "canon")

    rem_x0 = b_cam[2] + 1
    rem_x1 = b_sep[2]
    if rem_x1 - rem_x0 < 20:
        raise RuntimeError(f"Ancho insuficiente para iconos Sculpt/Aislar: {rem_x0}..{rem_x1}")
    mid_icon_x = (rem_x0 + rem_x1) // 2
    b_cam_sculpt = (rem_x0, b_cam[1], mid_icon_x, b_cam[3])
    b_cam_isolate = (mid_icon_x + 1, b_cam[1], rem_x1, b_cam[3])

    # Detectar bloque inferior (Ver Arma Completa + Exportar GLB) bajo 3. Canon
    x_mid = (b_unir[0] + b_sep[2]) // 2
    scan_y0 = b_can[3] + 6
    scan_y1 = roi[3]
    col_lum = arr_culata[scan_y0:scan_y1, x_mid - 4 : x_mid + 5].mean(axis=(1, 2))
    bright_ys = np.where(col_lum >= 72.0)[0] + scan_y0
    if len(bright_ys) == 0:
        raise RuntimeError("No se encontro el bloque de botones inferior (view_all / export_glbs)")

    scale = img_h / 900.0
    gap_tol = max(4, int(round(4 * scale)))
    blocks = []
    start_y = prev_y = int(bright_ys[0])
    for y in bright_ys[1:]:
        y = int(y)
        if y - prev_y <= gap_tol:
            prev_y = y
        else:
            blocks.append((start_y, prev_y))
            start_y = prev_y = y
    blocks.append((start_y, prev_y))
    valid_blocks = [g for g in blocks if (g[1] - g[0] + 1) >= max(32, int(round(38 * scale)))]
    if not valid_blocks:
        raise RuntimeError(f"Bloques inferiores demasiado pequenos: {blocks}")
    by0, by1 = valid_blocks[0]
    b_mid = (by0 + by1) // 2
    b_view_all = (b_unir[0], by0, b_sep[2], b_mid)
    b_export = (b_unir[0], b_mid + 1, b_sep[2], by1)

    buttons = {
        "UNIR": b_unir,
        "SEPARAR": b_sep,
        "culata": b_cul,
        "camara": b_cam,
        "canon": b_can,
        "camara_sculpt": b_cam_sculpt,
        "camara_isolate": b_cam_isolate,
        "view_all": b_view_all,
        "export_glbs": b_export,
    }
    print("[OK] Botones detectados:")
    for k, box in buttons.items():
        cx = (box[0] + box[2]) // 2
        cy = (box[1] + box[3]) // 2
        print(f"  - {k:15s}: bbox={box} center=({cx}, {cy})")
    return buttons, roi


def _ease_in_out(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def build_cursor_track(total_frames, click_events, buttons, roi, fps=12, scale=1.0):
    fscale = max(1, int(round(fps / 12.0)))
    centers = {
        k: ((b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0)
        for k, b in buttons.items()
    }
    idle_pos = (float(roi[0] - 160.0 * scale), float(roi[1] + 210.0 * scale))
    park_pos = (float(roi[0] - 55.0 * scale), float(roi[1] + 300.0 * scale))

    # Puntos clave (frame, x, y)
    waypoints = [(0, idle_pos[0], idle_pos[1])]
    prev_x, prev_y = idle_pos

    for idx, ev in enumerate(click_events):
        cf = ev["frame"]
        bx, by = centers[ev["button"]]
        glide_start = max(waypoints[-1][0] + 1, cf - 9 * fscale)
        if glide_start - waypoints[-1][0] > 8 * fscale:
            # Durante rotacion larga, reposar suavemente en zona neutra fuera del boton
            mid_f = waypoints[-1][0] + 5 * fscale
            drift_x = park_pos[0] if idx > 0 else prev_x
            drift_y = min(max(prev_y + 24.0 * scale, roi[1] + 180.0 * scale), roi[1] + 420.0 * scale)
            waypoints.append((mid_f, drift_x, drift_y))
            waypoints.append((glide_start, drift_x, drift_y))
        else:
            waypoints.append((glide_start, prev_x, prev_y))
        waypoints.append((cf, bx, by))
        waypoints.append((min(total_frames - 1, cf + 3 * fscale), bx, by))
        prev_x, prev_y = bx, by

    if waypoints[-1][0] < total_frames - 1:
        waypoints.append((min(total_frames - 1, waypoints[-1][0] + 10 * fscale), park_pos[0], park_pos[1]))
        waypoints.append((total_frames - 1, park_pos[0], park_pos[1]))

    track = []
    wp_i = 0
    for f in range(total_frames):
        while wp_i + 1 < len(waypoints) and f > waypoints[wp_i + 1][0]:
            wp_i += 1
        f0, x0, y0 = waypoints[wp_i]
        if wp_i + 1 >= len(waypoints) or f <= f0:
            track.append((x0, y0))
        else:
            f1, x1, y1 = waypoints[wp_i + 1]
            span = max(1, f1 - f0)
            t = _ease_in_out((f - f0) / span)
            track.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))

    press_scales = [1.0] * total_frames
    for ev in click_events:
        for df in range(2 * fscale):
            ff = ev["frame"] + df
            if 0 <= ff < total_frames:
                press_scales[ff] = 0.86
    return track, press_scales


def _create_cursor_sprite(scale=1.0):
    # Supersampling 3x sobre lienzo 96x96 -> 32x32
    ss = 3
    w = 34 * ss
    img = Image.new("RGBA", (w, w), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Punta exactamente en (3, 3) en coords base
    pts = [
        (3, 3),
        (3, 27),
        (9, 21),
        (14, 30),
        (17, 28),
        (12, 19),
        (21, 19),
    ]
    pts_ss = [(x * ss, y * ss) for x, y in pts]
    shadow_ss = [((x + 1.5) * ss, (y + 2.0) * ss) for x, y in pts]
    d.polygon(shadow_ss, fill=(0, 0, 0, 110))
    d.polygon(pts_ss, fill=(255, 255, 255, 255), outline=(17, 24, 39, 255), width=max(2, int(2.2 * ss)))
    target_sz = max(16, int(round(34 * scale)))
    resized = img.resize((target_sz, target_sz), Image.Resampling.LANCZOS)
    tip_offset = int(round(3 * scale))
    return resized, (tip_offset, tip_offset)


def _step_for_frame(steps, f):
    for s in steps:
        if s["start"] <= f <= s["end"]:
            return s
    return steps[-1]


def compose_frames(meta, buttons, roi):
    os.makedirs(COMPOSED_DIR, exist_ok=True)
    for old_png in glob.glob(os.path.join(COMPOSED_DIR, "*.png")):
        try:
            os.remove(old_png)
        except OSError:
            pass
    raw_dir = meta["raw_dir"]
    total = meta["total_frames"]
    steps = meta["steps"]
    clicks = meta["click_events"]
    fps = int(meta.get("fps", 12))
    fscale = max(1, int(round(fps / 12.0)))

    sample = Image.open(os.path.join(raw_dir, "frame_0000.png"))
    img_w, img_h = sample.size
    s = img_h / 900.0

    def _px(v):
        return int(round(v * s))

    font_top = ImageFont.truetype(FONT_BOLD, max(10, _px(14)))
    font_badge = ImageFont.truetype(FONT_BOLD, max(10, _px(14)))
    font_title = ImageFont.truetype(FONT_BOLD, max(14, _px(24)))
    font_sub = ImageFont.truetype(FONT_REG, max(12, _px(18)))
    font_toast = ImageFont.truetype(FONT_BOLD, max(11, _px(16)))

    track, press_scales = build_cursor_track(total, clicks, buttons, roi, fps=fps, scale=s)
    cursor_normal, tip_normal = _create_cursor_sprite(1.0 * s)
    cursor_press, tip_press = _create_cursor_sprite(0.86 * s)

    card_x0 = _px(24)
    card_x1 = min(_px(900), roi[0] - _px(24))
    card_y1 = img_h - _px(24)
    card_y0 = card_y1 - _px(100)

    hl_frames = 11 * fscale
    ripple_frames = 6 * fscale

    for f in range(total):
        base = Image.open(os.path.join(raw_dir, f"frame_{f:04d}.png")).convert("RGBA")
        ov = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # 1. Resaltado sobre el boton clicado + ondas de clic
        for ev in clicks:
            dt = f - ev["frame"]
            if 0 <= dt <= hl_frames:
                bx0, by0, bx1, by1 = buttons[ev["button"]]
                alpha_box = int(215 * (1.0 - dt / float(hl_frames + 1)))
                d.rounded_rectangle(
                    (bx0 - _px(3), by0 - _px(3), bx1 + _px(3), by1 + _px(3)),
                    radius=max(4, _px(6)),
                    outline=(56, 189, 248, alpha_box),
                    width=max(2, _px(3)),
                )
            if 0 <= dt <= ripple_frames:
                bx0, by0, bx1, by1 = buttons[ev["button"]]
                cx_b = (bx0 + bx1) / 2.0
                cy_b = (by0 + by1) / 2.0
                rad = (8.0 + (dt / float(fscale)) * 4.5) * s
                alpha_r = int(235 * (1.0 - dt / float(ripple_frames + 1)))
                d.ellipse(
                    (cx_b - rad, cy_b - rad, cx_b + rad, cy_b + rad),
                    outline=(250, 204, 21, alpha_r),
                    width=max(2, _px(3)),
                )

        # 2. Pill superior discreto en zona libre del visor (sin tapar Object/Sculpt Mode)
        top_txt = "BLENDER 5.2 · PANEL N > ARMA · GUÍA RÁPIDA"
        tb = d.textbbox((0, 0), top_txt, font=font_top)
        tw = tb[2] - tb[0]
        pill_w = tw + _px(28)
        pill_x0 = max(_px(410), (roi[0] - pill_w) // 2 + _px(40))
        pill_y0 = _px(104)
        d.rounded_rectangle(
            (pill_x0, pill_y0, pill_x0 + pill_w, pill_y0 + _px(30)),
            radius=max(8, _px(14)),
            fill=(15, 20, 30, 205),
            outline=(56, 189, 248, 125),
            width=1,
        )
        d.text((pill_x0 + _px(14), pill_y0 + _px(6)), top_txt, font=font_top, fill=(226, 232, 240, 245))

        # 3. Tarjeta inferior izquierda
        step = _step_for_frame(steps, f)
        is_last = step["step_id"] == 8
        accent = (16, 185, 129, 255) if is_last else (6, 182, 212, 255)
        border = (16, 185, 129, 210) if is_last else (56, 189, 248, 185)

        d.rounded_rectangle(
            (card_x0, card_y0, card_x1, card_y1),
            radius=max(8, _px(14)),
            fill=(15, 20, 30, 224),
            outline=border,
            width=max(2, _px(2)),
        )

        # Badge PASO X / 8
        badge_txt = step["badge"]
        bb = d.textbbox((0, 0), badge_txt, font=font_badge)
        bw = bb[2] - bb[0] + _px(20)
        bx_end = card_x0 + _px(18) + bw
        d.rounded_rectangle(
            (card_x0 + _px(18), card_y0 + _px(14), bx_end, card_y0 + _px(40)),
            radius=max(6, _px(9)),
            fill=accent,
        )
        d.text((card_x0 + _px(28), card_y0 + _px(17)), badge_txt, font=font_badge, fill=(10, 15, 24, 255))

        # Titulo y subtitulo
        d.text((bx_end + _px(14), card_y0 + _px(11)), step["title"], font=font_title, fill=(248, 250, 252, 255))
        d.text((card_x0 + _px(18), card_y0 + _px(54)), step["subtitle"], font=font_sub, fill=(226, 232, 240, 250))

        # 4. Toast de confirmacion en Paso 8 con icono vectorial check
        if "toast" in step and step["toast_start"] <= f <= step["toast_end"]:
            t_txt = step["toast"]
            tb2 = d.textbbox((0, 0), t_txt, font=font_toast)
            tw2 = tb2[2] - tb2[0]
            ty1 = card_y0 - _px(12)
            ty0 = ty1 - _px(38)
            d.rounded_rectangle(
                (card_x0, ty0, card_x0 + tw2 + _px(56), ty1),
                radius=max(6, _px(11)),
                fill=(6, 78, 59, 238),
                outline=(52, 211, 153, 240),
                width=max(2, _px(2)),
            )
            icx = card_x0 + _px(22)
            icy = (ty0 + ty1) // 2
            r_chk = max(6, _px(10))
            d.ellipse((icx - r_chk, icy - r_chk, icx + r_chk, icy + r_chk), fill=(16, 185, 129, 255))
            d.line(
                (icx - _px(5), icy, icx - _px(1), icy + _px(4), icx + _px(6), icy - _px(4)),
                fill=(255, 255, 255, 255),
                width=max(2, _px(2)),
                joint="curve",
            )
            d.text((card_x0 + _px(40), ty0 + _px(8)), t_txt, font=font_toast, fill=(236, 253, 245, 255))

        # 5. Barra de progreso inferior con divisores por paso
        bar_y0 = img_h - max(4, _px(5))
        d.rectangle((0, bar_y0, img_w, img_h), fill=(30, 41, 59, 220))
        prog_w = int(round(img_w * (f + 1) / total))
        d.rectangle((0, bar_y0, prog_w, img_h), fill=(34, 211, 238, 255))
        for st in steps[1:]:
            sx = int(round(img_w * st["start"] / total))
            d.line((sx, bar_y0, sx, img_h), fill=(15, 23, 42, 255), width=max(2, _px(2)))

        # 6. Cursor vectorial
        cx, cy = track[f]
        if press_scales[f] < 0.95:
            cur_img, tip = cursor_press, tip_press
        else:
            cur_img, tip = cursor_normal, tip_normal
        ov.alpha_composite(cur_img, (int(round(cx)) - tip[0], int(round(cy)) - tip[1]))

        composed = Image.alpha_composite(base, ov).convert("RGB")
        composed.save(os.path.join(COMPOSED_DIR, f"frame_{f:04d}.png"), optimize=False)

    print(f"[OK] Compuestos {total} frames ({img_w}x{img_h}) en {COMPOSED_DIR}")


def encode_outputs(fps):
    pattern = os.path.join(COMPOSED_DIR, "frame_%04d.png")
    cmd = [
        sys.executable,
        SHAREABLE_ENCODER,
        "--input",
        pattern,
        "--fps",
        str(fps),
        "--out-mp4",
        OUT_MP4_1080,
        "--out-gif",
        OUT_GIF,
        "--width",
        "1920",
        "--height",
        "1080",
        "--gif-width",
        "1280",
        "--gif-height",
        "720",
        "--gif-fps",
        "12",
        "--cq",
        "17",
    ]
    subprocess.run(cmd, check=True)
    shutil.copy2(OUT_MP4_1080, OUT_MP4)
    print(f"[OK] MP4 1080p: {OUT_MP4_1080} ({os.path.getsize(OUT_MP4_1080) / (1024 * 1024):.2f} MB)")
    print(f"[OK] GIF HD: {OUT_GIF} ({os.path.getsize(OUT_GIF) / (1024 * 1024):.2f} MB)")


def main():
    meta_path = os.path.join(FRAMES_DIR, "metadata.json")
    with open(meta_path, "r", encoding="utf-8") as fh:
        meta = json.load(fh)

    sample = Image.open(os.path.join(meta["raw_dir"], "frame_0000.png"))
    img_w, img_h = sample.size
    buttons, roi = detect_buttons(meta, img_w, img_h)
    compose_frames(meta, buttons, roi)
    encode_outputs(meta["fps"])


if __name__ == "__main__":
    main()
