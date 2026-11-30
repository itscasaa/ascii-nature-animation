#!/usr/bin/env python3
"""
nature_ascii.py — Ultra-Detailed, Multi-Colored 3D Procedural ASCII Animation Engine
Inspired by & surpassing edwardjones7/ascii-art (bloom3d.py & butterfly.py) while keeping
100% of the Pinterest "nature" logo reveal choreography + adding rich 3D visual effects:

1. Crystal-Clear Separated 3D Letters ('n', 'a', 't' / 'u', 'r', 'e'):
   - Eroded & gutter-separated letter masks so 'n', 'a', 't' on top and 'u', 'r', 'e' on bottom
     never merge together and their inner holes ('a', 'u', 'e') are 100% open & sharp.
   - Each of the 6 letters has its own 3D depth plane, 3D rounded bevel normals, directional
     contour outline ('-', '/', '|', '\\'), and a vibrant multi-colored iridescent gradient
     with an animated rainbow/prismatic light wave sweeping across the letters!

2. 5-Color Botanical 3D Parametric Leaves (3,456 vertices per leaf):
   - Central midrib ridge + 5 pairs of diagonal lateral veins + analytical 3D normals.
   - Each leaf has a rich gradient from Emerald -> Spring Mint -> Cyber Cyan -> Golden Sunbeam Tips.

3. Rich Multi-Layered Background & Foreground Animations:
   - Terminal Typing Intro ("nature()_") with matrix glitch burst
   - 3D Ambient Starfield & Floating Firefly Spores (240 3D particles with parallax)
   - Counter-Rotating Double 3D Energy Rings (Emerald inner ring + Golden-Amber outer dashed ring)
   - Prismatic Rainbow Comet Wake Trails behind orbiting leaves
   - Golden-Mint 3D Shockwave Ring when the 3 crown leaves lock into place (t = 5.0s)
   - Wind Disintegration Finale (t = 7.4s .. 9.0s) where the leaves and letters scatter into
     glowing colorful letters of "nature" carried by 3D wind turbulence (exact bloom3d.py finale!)
"""

import glob
import math
import os
import shutil
import sys
import time

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

# ── 1. Canvas & Grid Configuration ──
W, H = 1080, 820          # High-resolution canvas
FONT_SIZE = 8             # Dense crisp monospace grid (~220 cols x 82 rows)
FPS_RECORD = 50           # 50 FPS = exact 20ms (2 centiseconds) per frame in GIF (zero judder!)
DURATION = 9.2            # 9.2s full cycle: 0..7.2s exact Pinterest reveal + 7.2..9.2s bloom3d wind scatter finale!
MESSAGE = "nature "
TYPED = "nature()"
RAMP = ".:;=+*xo%#&@"
GLITCH = "01<>{}[]#$%&*+=?!ABXZ"
BG = (0, 0, 0)
SCALE = 325
CY = H * 0.49
CAM = 5.0

LIGHT = np.array([-0.42, -0.65, 0.86], dtype=np.float32)
LIGHT_N = LIGHT / np.linalg.norm(LIGHT)
VIEW = np.array([0.0, 0.0, 1.0], dtype=np.float32)
HALF = (LIGHT_N + VIEW) / np.linalg.norm(LIGHT_N + VIEW)
WIND = np.array([1.55, 0.28, 0.65], dtype=np.float32)
BLOW_START = 7.35

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REF_DIR = os.environ.get(
    "NATURE_ASCII_REF_DIR",
    os.path.join(BASE_DIR, "ref_frames")
    if os.path.isdir(os.path.join(BASE_DIR, "ref_frames"))
    else "/root/scratch/pinterest-ref/frames_60fps",
)
OUT_DIR = os.environ.get("NATURE_ASCII_OUT_DIR", os.path.join(BASE_DIR, "ascii_frames"))

RAMP_ARR = np.array(list(RAMP))
LETTERS = np.array([c for c in MESSAGE if c != " "])

# Multi-color botanical palettes for the 5 leaves (Emerald, Mint-Cyan, Golden-Lime, Aqua-Teal, Spring-Green)
LEAF_PALETTES = [
    np.array([[0.06, 0.45, 0.25], [0.18, 0.78, 0.46], [0.42, 0.98, 0.68], [0.88, 1.00, 0.62]], dtype=np.float32),
    np.array([[0.05, 0.42, 0.38], [0.14, 0.76, 0.64], [0.38, 0.96, 0.88], [0.82, 1.00, 0.95]], dtype=np.float32),
    np.array([[0.12, 0.48, 0.18], [0.32, 0.82, 0.36], [0.62, 0.98, 0.48], [1.00, 0.95, 0.52]], dtype=np.float32),
    np.array([[0.06, 0.40, 0.32], [0.20, 0.74, 0.54], [0.48, 0.96, 0.76], [0.92, 0.98, 0.70]], dtype=np.float32),
    np.array([[0.08, 0.46, 0.28], [0.24, 0.80, 0.48], [0.52, 0.98, 0.66], [0.96, 0.92, 0.55]], dtype=np.float32),
]

# Distinct vibrant colors for each of the 6 letters of "nat" / "ure"
# 0:'n' (Ice Cyan-White), 1:'a' (Mint Pearl-White), 2:'t' (Golden Warm-White),
# 3:'u' (Aqua Sky-White), 4:'r' (Lavender Rose-White), 5:'e' (Sunbeam Amber-White)
LETTER_TINTS = np.array(
    [
        [0.72, 0.96, 1.00],  # n - Cyber Ice Cyan
        [0.75, 1.00, 0.86],  # a - Luminous Mint
        [1.00, 0.94, 0.72],  # t - Warm Sunbeam Gold
        [0.68, 0.90, 1.00],  # u - Electric Sky Blue
        [0.96, 0.78, 1.00],  # r - Orchid Lavender
        [1.00, 0.86, 0.68],  # e - Amber Peach
    ],
    dtype=np.float32,
)
LETTER_CHARS = ["n", "a", "t", "u", "r", "e"]


def ss(a, b, x):
    """Cubic Hermite Smoothstep."""
    k = np.clip((x - a) / (b - a), 0.0, 1.0)
    return k * k * (3.0 - 2.0 * k)


def hsv_to_rgb_vec(h, s, v):
    """Vectorized HSV to RGB in [0..1]."""
    h = h % 1.0
    i = np.floor(h * 6.0).astype(int)
    f = h * 6.0 - i
    p = v * (1.0 - s)
    q = v * (1.0 - f * s)
    t = v * (1.0 - (1.0 - f) * s)
    i_mod = i % 6
    r = np.select([i_mod == 0, i_mod == 1, i_mod == 2, i_mod == 3, i_mod == 4], [v, q, p, p, t], v)
    g = np.select([i_mod == 0, i_mod == 1, i_mod == 2, i_mod == 3, i_mod == 4], [t, v, v, q, p], p)
    b = np.select([i_mod == 0, i_mod == 1, i_mod == 2, i_mod == 3, i_mod == 4], [p, p, t, v, v], q)
    return np.stack([r, g, b], axis=-1).astype(np.float32)


# ── 2. Build 3D Parametric Leaf Template (U=72, V=48 -> 3,456 vertices per leaf) ──
LU, LV = 72, 48
lu = np.linspace(0.0, 1.0, LU, dtype=np.float32)[:, None]
lv = np.linspace(-1.0, 1.0, LV, dtype=np.float32)[None, :]

LEAF_PROFILE_W = (np.maximum(0.0, np.sin(np.pi * (lu ** 0.88))) ** 0.82).astype(np.float32)
LEAF_LOCAL_U = (lu - 0.5) * np.ones_like(lv)
LEAF_LOCAL_V = lv * LEAF_PROFILE_W * 0.52

midrib = np.exp(-((lv / 0.10) ** 2)) * 0.24 * np.sin(np.pi * lu)
vein_phase = np.cos((lu * 5.5 - np.abs(lv) * 1.65) * 2.0 * np.pi)
lateral_veins = (
    np.maximum(0.0, vein_phase) ** 3
    * (np.abs(lv) > 0.09)
    * (np.abs(lv) < 0.88)
    * 0.15
    * np.sin(np.pi * lu)
)
dome_arch = np.sin(np.pi * lu) * (1.0 - 0.65 * (lv ** 2)) * 0.44
LEAF_LOCAL_Z = (dome_arch + midrib + lateral_veins).astype(np.float32)

_leaf_pts = np.stack([LEAF_LOCAL_U, LEAF_LOCAL_V, LEAF_LOCAL_Z], axis=-1)
_leaf_n = np.cross(np.gradient(_leaf_pts, axis=0), np.gradient(_leaf_pts, axis=1))
_leaf_n /= np.linalg.norm(_leaf_n, axis=-1, keepdims=True) + 1e-9
if np.mean(_leaf_n[:, :, 2]) < 0:
    _leaf_n = -_leaf_n
LEAF_TEMPLATE_NRM = _leaf_n.reshape(-1, 3).astype(np.float32)

LEAF_TEMPLATE_AO = (
    (0.35 + 0.65 * (lu ** 0.5)) * (1.0 - 0.28 * (np.abs(lv) ** 2.5)) + midrib * 0.65
).reshape(-1).astype(np.float32)

# Precompute per-palette leaf colors
LEAF_TEMPLATE_COLS = []
_cu = np.clip(lu * 0.82 + 0.18 * (1.0 - np.abs(lv)), 0.0, 1.0) * 3.0
_i0 = np.minimum(_cu.astype(int), 2)
_fr = (_cu - _i0)[..., None]
_vein_boost = (midrib * 1.1 + lateral_veins * 0.9)[..., None]
for pal in LEAF_PALETTES:
    c_arr = pal[_i0] * (1.0 - _fr) + pal[_i0 + 1] * _fr
    c_arr = np.clip(c_arr + _vein_boost * np.array([0.25, 0.38, 0.22], dtype=np.float32), 0.0, 1.0)
    LEAF_TEMPLATE_COLS.append(c_arr.reshape(-1, 3).astype(np.float32))

rng_global = np.random.default_rng(19)
LEAF_PID = rng_global.integers(0, 10_000, LU * LV)
LEAF_JIT = (rng_global.normal(size=(LU * LV, 3)) * np.array([0.55, 0.55, 0.75])).astype(np.float32)


def spawn_3d_leaf(cx_world, cy_world, angle_rad, length_world, width_world, palette_idx=0, z_offset=0.35, tilt_3d=0.18):
    u_flat = LEAF_LOCAL_U.reshape(-1) * length_world
    v_flat = LEAF_LOCAL_V.reshape(-1) * width_world
    z_flat = LEAF_LOCAL_Z.reshape(-1) * (0.40 * max(length_world, 0.15))

    ca, sa = math.cos(angle_rad), math.sin(angle_rad)
    ct, st = math.cos(tilt_3d), math.sin(tilt_3d)

    u_tilted = u_flat * ct - z_flat * st
    z_tilted = u_flat * st + z_flat * ct

    wx = cx_world + u_tilted * ca - v_flat * sa
    wy = cy_world + u_tilted * sa + v_flat * ca
    wz = z_offset + z_tilted

    pos = np.stack([wx, wy, wz], axis=-1).astype(np.float32)

    nx0, ny0, nz0 = LEAF_TEMPLATE_NRM[:, 0], LEAF_TEMPLATE_NRM[:, 1], LEAF_TEMPLATE_NRM[:, 2]
    nx_t = nx0 * ct - nz0 * st
    nz_t = nx0 * st + nz0 * ct
    nx = nx_t * ca - ny0 * sa
    ny = nx_t * sa + ny0 * ca
    nrm = np.stack([nx, ny, nz_t], axis=-1).astype(np.float32)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True) + 1e-9

    col = LEAF_TEMPLATE_COLS[palette_idx % len(LEAF_TEMPLATE_COLS)]
    return pos, nrm, col, LEAF_TEMPLATE_AO


# ── 3. Build 3D Ambient Starfield / Bioluminescent Firefly Spores ──
N_SPORES = 220
SPORE_BASE_POS = np.column_stack(
    [
        rng_global.uniform(-1.55, 1.55, N_SPORES),
        rng_global.uniform(-1.18, 1.18, N_SPORES),
        rng_global.uniform(-0.85, -0.25, N_SPORES),
    ]
).astype(np.float32)
SPORE_PHASE = rng_global.uniform(0.0, 2.0 * math.pi, N_SPORES).astype(np.float32)
SPORE_SPEED = rng_global.uniform(0.6, 1.4, N_SPORES).astype(np.float32)
SPORE_HUE = rng_global.uniform(0.28, 0.56, N_SPORES).astype(np.float32)  # Emerald-Cyan-Gold hues


# ── 4. Build Crystal-Clear Separated 3D "nat" / "ure" Typography Cloud ──
TYPO_CENTER_X = 367.5
TYPO_CENTER_Y = 203.0
WORLD_PER_REF_PX = 1.0 / 61.0


def ref_px_to_world(px_x, px_y):
    wx = (px_x - TYPO_CENTER_X) * WORLD_PER_REF_PX
    wy = (TYPO_CENTER_Y - px_y) * WORLD_PER_REF_PX
    return wx, wy


def build_typography_3d_cloud(ref_files):
    """
    Extracts the 6 letters ('n', 'a', 't' on top row, 'u', 'r', 'e' on bottom row),
    carves explicit separation gutters and erodes stroke edges by 1px so adjacent letters
    NEVER merge and inner letter counters ('a', 'u', 'e') are wide open and unmistakable!
    Assigns each letter a distinct letter_id (0..5) and distinct Z-depth plane so edge_chars()
    draws a complete '-', '/', '|', '\\' border around EVERY single letter!
    """
    im_final = np.array(Image.open(ref_files[min(380, len(ref_files) - 1)]).convert("RGB"))
    x0, y0, x1, y1 = 312, 184, 424, 274

    # Use Blue channel > 180 to cleanly exclude the green leaves (which have Blue == 117)
    raw_mask = im_final[y0:y1, x0:x1, 2] > 185

    # Erode by 1px at original resolution to widen letter counters ('a', 'e', 'u') and inter-letter gaps
    clean_mask = ndimage.binary_erosion(raw_mask, iterations=1)

    # Explicitly carve clean 2px gutters between the 6 letters in local crop coordinates:
    # 1. Horizontal gap between top row ("nat") and bottom row ("ure"): y_ref = 232..235 -> y_local = 48..51
    clean_mask[47:51, :] = False
    # 2. Top row ("nat"):
    #    'n' is x_local 0..40, 'a' is x_local 42..79, 't' is x_local 81..112
    clean_mask[0:49, 40:43] = False
    clean_mask[0:49, 79:82] = False
    # 3. Bottom row ("ure"):
    #    'u' is x_local 0..41, 'r' is x_local 43..67, 'e' is x_local 69..112
    clean_mask[49:90, 41:44] = False
    clean_mask[49:90, 67:70] = False

    # Upsample 3x for ultra-dense 3D point cloud
    scale_up = 3
    sh, sw = clean_mask.shape[0] * scale_up, clean_mask.shape[1] * scale_up
    mask_hi = (
        np.array(
            Image.fromarray((clean_mask.astype(np.uint8) * 255)).resize(
                (sw, sh), Image.Resampling.NEAREST
            )
        )
        > 128
    )

    # Compute 3D rounded bevel heightfield via Euclidean Distance Transform inside each letter stroke
    dist = ndimage.distance_transform_edt(mask_hi).astype(np.float32)
    max_d = max(float(dist.max()), 1.0)
    bevel_h = np.clip(dist / (max_d * 0.75), 0.0, 1.0) ** 0.62
    bevel_pil = Image.fromarray((bevel_h * 255).astype(np.uint8))
    bevel_smooth = (
        np.array(bevel_pil.filter(ImageFilter.GaussianBlur(radius=1.1)), dtype=np.float32) / 255.0
    )
    height = np.where(mask_hi, bevel_smooth, 0.0)

    # Analytical 3D surface normals for the beveled letters
    gy, gx = np.gradient(height)
    nx = -gx * 3.5
    ny = gy * 3.5
    nz = np.ones_like(height)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
    nrm_grid = np.stack([nx / norm, ny / norm, nz / norm], axis=-1)

    ys, xs = np.nonzero(mask_hi)
    local_x = (xs.astype(np.float32) + 0.5) / scale_up
    local_y = (ys.astype(np.float32) + 0.5) / scale_up
    ref_x = x0 + local_x
    ref_y = y0 + local_y

    # Classify each vertex into one of the 6 letters (0='n', 1='a', 2='t', 3='u', 4='r', 5='e')
    is_top = local_y < 49.0
    letter_id = np.zeros(len(xs), dtype=np.int32)
    # Top row: n (0), a (1), t (2)
    letter_id = np.where(is_top & (local_x < 41.5), 0, letter_id)
    letter_id = np.where(is_top & (local_x >= 41.5) & (local_x < 80.5), 1, letter_id)
    letter_id = np.where(is_top & (local_x >= 80.5), 2, letter_id)
    # Bottom row: u (3), r (4), e (5)
    letter_id = np.where((~is_top) & (local_x < 42.5), 3, letter_id)
    letter_id = np.where((~is_top) & (local_x >= 42.5) & (local_x < 68.5), 4, letter_id)
    letter_id = np.where((~is_top) & (local_x >= 68.5), 5, letter_id)

    # Push each letter slightly outward from the typography center by 5% so the inter-letter gaps
    # and inner holes are even more spacious and legible on the ASCII grid!
    wx, wy = ref_px_to_world(ref_x, ref_y)
    # Extra vertical breathing room between "nat" (top row) and "ure" (bottom row)
    wy = np.where(is_top, wy + 0.035, wy - 0.045)
    # Extra horizontal breathing room between left/middle/right letters
    col_slot = np.where(
        letter_id % 3 == 0, -0.045, np.where(letter_id % 3 == 1, 0.0, 0.045)
    )
    wx = wx + col_slot

    h_pts = height[ys, xs]
    # Stagger base Z-depth by 0.26 between adjacent letters so edge_chars() sees a depth jump > 0.22
    # at EVERY letter boundary and draws complete '-', '/', '|', '\\' outlines around every letter!
    letter_z_step = (letter_id % 3) * 0.26 + (letter_id // 3) * 0.14
    wz = 0.10 + letter_z_step + h_pts * 0.36

    pos = np.stack([wx, wy, wz], axis=-1).astype(np.float32)
    nrm = nrm_grid[ys, xs].astype(np.float32)
    # Boost ridge luminance at the center of each letter stroke so the core shines brightly
    ao = (0.35 + 0.65 * (h_pts ** 0.7)).astype(np.float32)
    col = LETTER_TINTS[letter_id]

    n_pts = len(xs)
    pid = rng_global.integers(0, 10_000, n_pts)
    jit = (rng_global.normal(size=(n_pts, 3)) * np.array([0.5, 0.5, 0.7])).astype(np.float32)
    # Stagger wind disintegration delay per letter (top-left 'n' to bottom-right 'e')
    delay = (BLOW_START + 0.18 + 0.09 * letter_id + rng_global.uniform(0.0, 0.22, n_pts)).astype(
        np.float32
    )

    return {
        "pos": pos,
        "nrm": nrm,
        "col": col,
        "ao": ao,
        "h_pts": h_pts.astype(np.float32),
        "letter_id": letter_id,
        "pid": pid,
        "jit": jit,
        "delay": delay,
        "ref_x": np.clip(np.round(ref_x).astype(int), 0, 735),
        "ref_y": np.clip(np.round(ref_y).astype(int), 0, 413),
    }


def extract_frame_leaves(ref_pil):
    im = np.array(ref_pil, dtype=np.float32) / 255.0
    r_ch, g_ch, b_ch = im[:, :, 0], im[:, :, 1], im[:, :, 2]

    green_mask = (g_ch > 0.35) & (g_ch > r_ch + 0.12)
    labeled, n_comp = ndimage.label(green_mask)

    leaves = []
    for c in range(1, n_comp + 1):
        mask = labeled == c
        area = int(mask.sum())
        if area < 4:
            continue
        ys, xs = np.nonzero(mask)
        cy, cx = float(ys.mean()), float(xs.mean())
        if area < 25 and cy > 200 and cx > 310 and cx < 425:
            continue

        dy, dx = ys - cy, xs - cx
        if len(dx) >= 4:
            cov = np.cov(dx, dy)
            eigvals, eigvecs = np.linalg.eigh(cov)
            vx, vy = float(eigvecs[0, 1]), float(-eigvecs[1, 1])
            ang_world = math.atan2(vy, vx)
            wx, wy = ref_px_to_world(cx, cy)
            if math.cos(ang_world) * wx + math.sin(ang_world) * (wy - 0.1) < 0:
                ang_world += math.pi
            length_px = max(4.0 * math.sqrt(max(float(eigvals[1]), 0.5)), 4.5)
            width_px = max(4.0 * math.sqrt(max(float(eigvals[0]), 0.3)), 2.5)
        else:
            wx, wy = ref_px_to_world(cx, cy)
            ang_world = math.atan2(wy, wx)
            length_px, width_px = 5.0, 3.0

        # Shift crown leaves slightly higher (+0.04) to match the expanded top row "nat"
        if cy < 185:
            wy += 0.045
        length_w = length_px * WORLD_PER_REF_PX * 1.08
        width_w = width_px * WORLD_PER_REF_PX * 1.12
        leaves.append((wx, wy, ang_world, length_w, width_w))

    # Sort leaves consistently by angle so each leaf keeps its distinct color palette
    leaves.sort(key=lambda item: math.atan2(item[1], item[0]))
    return leaves, im


# ── 5. Vectorized 3D Scene Builder & Z-Buffer Rasterizer ──
def rasterize_3d_scene(
    t, ref_pil, typo_cloud, trail_history, cols, rows, cw, ch, w_px, h_px, cy_px, scale_px
):
    leaves, im_norm = extract_frame_leaves(ref_pil)

    pos_list, nrm_list, col_list, ao_list, kind_list, fade_list, fly_list, pid_list = (
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    )

    # A. 3D Ambient Bioluminescent Firefly Spores (adds rich depth & colorful background motion)
    spore_vis = float(ss(0.3, 1.2, t) * (1.0 - ss(8.4, 9.1, t)))
    if spore_vis > 0.02:
        sp_pos = SPORE_BASE_POS.copy()
        sp_pos[:, 0] += 0.14 * np.sin(t * SPORE_SPEED + SPORE_PHASE)
        sp_pos[:, 1] += 0.12 * np.cos(t * SPORE_SPEED * 0.8 + SPORE_PHASE)
        sp_pulse = (0.35 + 0.65 * (0.5 + 0.5 * np.sin(t * 3.2 + SPORE_PHASE))) * spore_vis
        sp_col = hsv_to_rgb_vec(SPORE_HUE + 0.08 * math.sin(t * 0.7), 0.75, 1.0) * sp_pulse[:, None]
        sp_nrm = np.tile(np.array([0.0, 0.0, 1.0], dtype=np.float32), (N_SPORES, 1))
        pos_list.append(sp_pos)
        nrm_list.append(sp_nrm)
        col_list.append(sp_col)
        ao_list.append(sp_pulse * 0.85)
        kind_list.append(np.full(N_SPORES, 1, dtype=np.int32))
        fade_list.append(sp_pulse)
        fly_list.append(np.zeros(N_SPORES, dtype=bool))
        pid_list.append(np.arange(N_SPORES, dtype=np.int32))

    # B. Spawn 3D Parametric Multi-Color Leaves & Record Rainbow Comet Trails
    current_leaf_centers = []
    for li, (wx, wy, ang, lw, ww) in enumerate(leaves):
        tilt = 0.22 * math.sin(t * 3.0 + li * 1.3)
        l_pos, l_nrm, l_col, l_ao = spawn_3d_leaf(
            wx, wy, ang, lw, ww, palette_idx=li, z_offset=0.65 + li * 0.04, tilt_3d=tilt
        )
        # Apply bloom3d.py wind disintegration finale when t > BLOW_START (7.35s)
        l_delay = BLOW_START + 0.08 * li
        tau = max(0.0, t - l_delay)
        brk = max(0.0, tau - 0.18)
        if tau > 0.0:
            l_pos = (
                l_pos
                + WIND[None, :] * (tau ** 2) * 1.45
                + LEAF_JIT * ((brk ** 1.45) * 0.75)
            )
            l_pos[:, 2] += 0.12 * np.sin(tau * 5.5 + (LEAF_PID % 7)) * brk
            keep = (brk == 0.0) | ((LEAF_PID % 8) == 0)
            l_fade = np.clip(1.0 - tau / 1.45, 0.0, 1.0) * keep
            l_fly = np.full(len(l_pos), brk > 0.0, dtype=bool)
        else:
            l_fade = np.ones(len(l_pos), dtype=np.float32)
            l_fly = np.zeros(len(l_pos), dtype=bool)

        pos_list.append(l_pos)
        nrm_list.append(l_nrm)
        col_list.append(l_col)
        ao_list.append(l_ao)
        kind_list.append(np.full(len(l_pos), 10 + li, dtype=np.int32))  # 10..14 = Green Leaves
        fade_list.append(l_fade.astype(np.float32))
        fly_list.append(l_fly)
        pid_list.append(LEAF_PID)
        current_leaf_centers.append((wx, wy, ang, lw, ww, li))

    # Update 3D Prismatic Comet Trail history during leaf movement (0.3s .. 5.15s)
    if 0.3 <= t <= 5.15 and current_leaf_centers:
        trail_history.append((t, current_leaf_centers))
    trail_history[:] = [(ts, lc) for (ts, lc) in trail_history if 0.02 <= (t - ts) <= 0.48]

    if 0.35 <= t <= 5.15 and trail_history:
        t_pts, t_cols, t_aos, t_fades = [], [], [], []
        for ts, lc_list in trail_history:
            age = t - ts
            fade = max(0.0, 1.0 - age / 0.48) ** 1.35
            if fade < 0.06:
                continue
            for wx, wy, ang, lw, ww, li in lc_list:
                rib = np.linspace(-0.38, 0.38, 11, dtype=np.float32) * ww
                ca, sa = math.cos(ang), math.sin(ang)
                tx = wx - rib * sa
                ty = wy + rib * ca
                tz = np.full_like(tx, -0.15 - age * 0.2)
                t_pts.append(np.stack([tx, ty, tz], axis=-1))
                # Prismatic color shift along the comet tail (Emerald -> Cyan -> Gold -> Magenta)
                hue = (0.36 + li * 0.07 + age * 0.85) % 1.0
                c_wake = hsv_to_rgb_vec(np.full(len(rib), hue), 0.78, 1.0) * fade
                t_cols.append(c_wake)
                t_aos.append(np.full(len(rib), fade * 0.85, dtype=np.float32))
                t_fades.append(np.full(len(rib), fade, dtype=np.float32))
        if t_pts:
            tp = np.concatenate(t_pts, axis=0)
            tn = np.tile(np.array([0.0, 0.0, 1.0], dtype=np.float32), (len(tp), 1))
            pos_list.append(tp)
            nrm_list.append(tn)
            col_list.append(np.concatenate(t_cols, axis=0))
            ao_list.append(np.concatenate(t_aos, axis=0))
            kind_list.append(np.full(len(tp), 1, dtype=np.int32))
            fade_list.append(np.concatenate(t_fades, axis=0))
            fly_list.append(np.zeros(len(tp), dtype=bool))
            pid_list.append(np.arange(len(tp), dtype=np.int32))

    # C. Double Counter-Rotating 3D Energy Orbit Rings (t = 1.6s .. 3.2s) + Crown Lockup Shockwave (t = 4.9s .. 5.8s)
    ring_alpha = float(ss(1.65, 2.15, t) * (1.0 - ss(2.75, 3.18, t)))
    if ring_alpha > 0.03:
        rcx, rcy = ref_px_to_world(368.5, 203.0)
        # Inner Emerald-Cyan Ring
        n_r1 = 380
        ra1 = np.linspace(0.0, 2.0 * math.pi, n_r1, dtype=np.float32) + t * 0.8
        r_rad1 = 61.5 * WORLD_PER_REF_PX * (0.92 + 0.10 * ss(1.65, 2.5, t))
        r1_pos = np.stack([rcx + r_rad1 * np.cos(ra1), rcy + r_rad1 * np.sin(ra1), np.full(n_r1, -0.08)], axis=-1)
        r1_col = hsv_to_rgb_vec((ra1 / (2.0 * math.pi) + t * 0.3) % 1.0 * 0.25 + 0.32, 0.72, 1.0) * ring_alpha

        # Outer Dashed Golden-Amber Counter-Rotating Ring
        n_r2 = 240
        ra2 = np.linspace(0.0, 2.0 * math.pi, n_r2, dtype=np.float32) - t * 1.1
        dash_mask = np.cos(ra2 * 12.0) > -0.1
        ra2 = ra2[dash_mask]
        n_r2_act = len(ra2)
        r_rad2 = 74.0 * WORLD_PER_REF_PX * (0.88 + 0.16 * ss(1.65, 2.6, t))
        r2_pos = np.stack([rcx + r_rad2 * np.cos(ra2), rcy + r_rad2 * np.sin(ra2), np.full(n_r2_act, -0.12)], axis=-1)
        r2_col = np.tile(np.array([1.00, 0.82, 0.38], dtype=np.float32) * (ring_alpha * 0.85), (n_r2_act, 1))

        r_pos = np.concatenate([r1_pos, r2_pos], axis=0).astype(np.float32)
        r_col = np.concatenate([r1_col, r2_col], axis=0).astype(np.float32)
        r_nrm = np.tile(np.array([0.0, 0.0, 1.0], dtype=np.float32), (len(r_pos), 1))
        pos_list.append(r_pos)
        nrm_list.append(r_nrm)
        col_list.append(r_col)
        ao_list.append(np.full(len(r_pos), ring_alpha * 0.9, dtype=np.float32))
        kind_list.append(np.full(len(r_pos), 1, dtype=np.int32))
        fade_list.append(np.full(len(r_pos), ring_alpha, dtype=np.float32))
        fly_list.append(np.zeros(len(r_pos), dtype=bool))
        pid_list.append(np.arange(len(r_pos), dtype=np.int32))

    # Expanding Golden-Emerald Harmonic Ripple when the 3 Crown Leaves lock above "nat" (t = 4.95s .. 5.85s)
    if 4.95 <= t <= 5.85:
        rip_prog = (t - 4.95) / 0.90
        rip_alpha = float(math.sin(rip_prog * math.pi) * (1.0 - rip_prog * 0.6))
        n_rip = 300
        ra_rip = np.linspace(0.0, 2.0 * math.pi, n_rip, dtype=np.float32)
        rcx, rcy = ref_px_to_world(349.0, 165.0)  # Center of the 3-leaf crown
        rad_rip = (18.0 + 78.0 * (rip_prog ** 0.75)) * WORLD_PER_REF_PX
        rip_pos = np.stack([rcx + rad_rip * np.cos(ra_rip), rcy + rad_rip * np.sin(ra_rip), np.full(n_rip, -0.15)], axis=-1).astype(np.float32)
        rip_col = hsv_to_rgb_vec(0.14 + 0.28 * rip_prog + 0.08 * np.sin(ra_rip * 3), 0.75, 1.0) * rip_alpha
        pos_list.append(rip_pos)
        nrm_list.append(np.tile(np.array([0.0, 0.0, 1.0], dtype=np.float32), (n_rip, 1)))
        col_list.append(rip_col)
        ao_list.append(np.full(n_rip, rip_alpha, dtype=np.float32))
        kind_list.append(np.full(n_rip, 1, dtype=np.int32))
        fade_list.append(np.full(n_rip, rip_alpha, dtype=np.float32))
        fly_list.append(np.zeros(n_rip, dtype=bool))
        pid_list.append(np.arange(n_rip, dtype=np.int32))

    # D. Crystal-Clear Separated 3D "nat" / "ure" Typography with Animated Iridescent Shimmer Wave
    if t >= 3.45:
        # Use blue channel > 0.38 on reference frame to track exact per-frame reveal of each letter
        b_ch = im_norm[:, :, 2]
        r_ch, g_ch = im_norm[:, :, 0], im_norm[:, :, 1]
        is_green_px = (g_ch > r_ch + 0.10) & (g_ch > b_ch + 0.10)
        white_now = (~is_green_px) & (b_ch > 0.36)

        active_typo = white_now[typo_cloud["ref_y"], typo_cloud["ref_x"]]
        if np.any(active_typo):
            t_pos = typo_cloud["pos"][active_typo].copy()
            t_nrm = typo_cloud["nrm"][active_typo]
            t_col = typo_cloud["col"][active_typo].copy()
            t_ao = typo_cloud["ao"][active_typo]
            t_lid = typo_cloud["letter_id"][active_typo]
            t_pid = typo_cloud["pid"][active_typo]
            t_jit = typo_cloud["jit"][active_typo]
            t_delay = typo_cloud["delay"][active_typo]

            # Animated iridescent shimmer wave sweeping diagonally across "nat" and "ure"
            wave_phase = (t_pos[:, 0] * 1.4 - t_pos[:, 1] * 1.1 - t * 1.6) % 1.0
            shimmer_rgb = hsv_to_rgb_vec(wave_phase, 0.55, 1.0)
            # Blend 68% distinct per-letter tint + 32% animated prismatic shimmer wave
            t_col = np.clip(t_col * 0.68 + shimmer_rgb * 0.38, 0.0, 1.0)

            # Wind disintegration finale (t > 7.5s)
            tau = np.maximum(0.0, t - t_delay)
            brk = np.maximum(0.0, tau - 0.16)
            if np.any(tau > 0.0):
                t_pos = (
                    t_pos
                    + WIND[None, :] * ((tau ** 2)[:, None] * 1.4)
                    + t_jit * (((brk ** 1.45) * 0.72)[:, None])
                )
                t_pos[:, 2] += 0.10 * np.sin(tau * 5.0 + (t_pid % 7)) * brk
                keep = (brk == 0.0) | ((t_pid % 9) == 0)
                t_fade = np.clip(1.0 - tau / 1.35, 0.0, 1.0) * keep
                t_fly = brk > 0.0
            else:
                t_fade = np.ones(len(t_pos), dtype=np.float32)
                t_fly = np.zeros(len(t_pos), dtype=bool)

            pos_list.append(t_pos)
            nrm_list.append(t_nrm)
            col_list.append(t_col)
            ao_list.append(t_ao)
            # Kind 20..25 encodes the exact letter index (20='n', 21='a', 22='t', 23='u', 24='r', 25='e')!
            kind_list.append(20 + t_lid)
            fade_list.append(t_fade.astype(np.float32))
            fly_list.append(t_fly)
            pid_list.append(t_pid)

    if not pos_list:
        return None

    pos = np.concatenate(pos_list, axis=0)
    nrm = np.concatenate(nrm_list, axis=0)
    col = np.concatenate(col_list, axis=0)
    ao = np.concatenate(ao_list, axis=0)
    kind = np.concatenate(kind_list, axis=0)
    fade = np.concatenate(fade_list, axis=0)
    flying = np.concatenate(fly_list, axis=0)
    pid = np.concatenate(pid_list, axis=0)

    # Gentle 3D breathing & subtle 3D yaw oscillation during the hero showcase hold (5.0s .. 7.4s)
    if 5.0 < t < 7.5:
        hold_w = float(ss(5.0, 5.4, t) * (1.0 - ss(7.2, 7.5, t)))
        breath = 1.0 + 0.015 * math.sin(2.0 * math.pi * (t - 5.0) / 1.8) * hold_w
        pos[:, :2] *= breath

    # 3D Blinn-Phong + Fresnel Rim + AO Shading
    depth = pos[:, 2]
    nd = np.abs(nrm[:, 2])
    diff = np.maximum(nrm @ LIGHT_N, 0.0)
    spec = np.maximum(nrm @ HALF, 0.0) ** 20
    rim = 0.25 * ((1.0 - nd) ** 2)
    lum = (0.26 + 0.94 * diff + rim) * (0.30 + 0.70 * ao)
    dof = 0.72 + 0.28 * np.clip((depth + 0.6) / 1.5, 0.0, 1.0)

    rgb = np.clip((col * lum[:, None] * 1.22 + 0.45 * spec[:, None]) * (dof * fade)[:, None], 0.0, 1.0)
    lumt = np.clip((lum + 0.45 * spec) * dof * fade, 0.0, 1.0)

    # Vectorized Perspective Projection & Z-Buffer
    k = CAM / np.maximum(CAM - depth, 0.1)
    c = np.floor((w_px / 2.0 + pos[:, 0] * k * scale_px) / cw).astype(int)
    r = np.floor((cy_px - pos[:, 1] * k * scale_px) / ch).astype(int)

    ok = (c >= 0) & (c < cols) & (r >= 0) & (r < rows) & (fade > 0.02)
    idx = np.nonzero(ok)[0]
    if len(idx) == 0:
        return None

    ids = r[idx] * cols + c[idx]
    # Priority Z-sort: Leaves (kind 10..14) > Typography (kind 20..25) > Trails/Spores (kind 1)
    layer_prio = np.where(kind[idx] >= 20, 2.0, np.where(kind[idx] >= 10, 4.0, 0.0))
    order = np.argsort(-(depth[idx] + layer_prio), kind="stable")
    uid, first = np.unique(ids[order], return_index=True)
    win = idx[order[first]]

    n_cells = rows * cols
    Lg = np.zeros(n_cells, dtype=np.float32)
    Cg = np.zeros((n_cells, 3), dtype=np.float32)
    Dg = np.full(n_cells, -3.0, dtype=np.float32)
    Kg = np.zeros(n_cells, dtype=np.int32)
    Fg = np.zeros(n_cells, dtype=bool)
    Pg = np.zeros(n_cells, dtype=np.int32)

    Lg[uid] = lumt[win]
    Cg[uid] = rgb[win]
    Dg[uid] = depth[win]
    Kg[uid] = kind[win]
    Fg[uid] = flying[win]
    Pg[uid] = pid[win]

    sh = (rows, cols)
    return (
        Lg.reshape(sh),
        Cg.reshape(sh + (3,)),
        Dg.reshape(sh),
        Kg.reshape(sh),
        Fg.reshape(sh),
        Pg.reshape(sh),
    )


def edge_chars(filled, D, cw, ch):
    """
    2D depth-map silhouette & inter-letter boundary detector.
    """
    F = np.where(filled, D, -3.0)
    Fp = np.pad(F, 1, constant_values=-3.0)
    nbs = [Fp[1:-1, 2:], Fp[1:-1, :-2], Fp[2:, 1:-1], Fp[:-2, 1:-1]]
    jump = np.max([np.abs(F - nb) for nb in nbs], axis=0)
    edge = filled & (jump > 0.20) & ((jump > 0.8) | (F >= np.max(nbs, axis=0)))
    gx = (Fp[1:-1, 2:] - Fp[1:-1, :-2]) / max(cw, 1)
    gy = (Fp[2:, 1:-1] - Fp[:-2, 1:-1]) / max(ch, 1)
    a = np.degrees(np.arctan2(-gx, -gy)) % 180
    ech = np.select(
        [(a < 22.5) | (a >= 157.5), a < 67.5, a < 112.5],
        ["-", "/", "|"],
        "\\",
    )
    return edge, ech


def compose_ascii_characters(Lg, Cg, Dg, Kg, Fg, Pg, msg_grid, cw, ch):
    """
    Composes the ASCII character grid and RGB colors so that:
      - Each letter of 'nat' and 'ure' has a bright directional contour outline ('-', '/', '|', '\\')
      - The interior of letter 'n' is filled with 'n' / ramp, 'a' with 'a' / ramp, 't' with 't' / ramp,
        'u' with 'u' / ramp, 'r' with 'r' / ramp, and 'e' with 'e' / ramp so every single letter is
        100% distinct and unmistakable at a glance!
      - The 3D leaves use the full 12-step luminance ramp + embedded 'nature ' message + vein edges!
    """
    solid = (Kg >= 10) & (~Fg)
    edge, ech = edge_chars(solid, Dg, cw, ch)

    # Base layer: 12-step luminance ramp
    chars = RAMP_ARR[np.clip((Lg * (len(RAMP) - 1)).astype(int), 0, len(RAMP) - 1)]

    # Leaf highlights (Kg in 10..14): embed repeating "nature " message grid
    is_leaf = (Kg >= 10) & (Kg < 20)
    chars = np.where(is_leaf & (Lg > 0.80), msg_grid, chars)

    # Typography interior (Kg in 20..25 -> letters 'n', 'a', 't', 'u', 'r', 'e'):
    # Fill bright interior core of each letter with its own letter or high-contrast glyph so the
    # human eye immediately reads "n  a  t" on top and "u  r  e" on bottom!
    for lid, lch in enumerate(LETTER_CHARS):
        in_this_letter = (Kg == (20 + lid)) & (~edge)
        # Outer bevel of the letter uses ramp characters; bright inner core uses the letter itself + '@'/'#'
        chars = np.where(in_this_letter & (Lg > 0.62), lch, chars)

    # Apply directional contour edges ('-', '/', '|', '\\') on all leaves and letters
    chars = np.where(edge, ech, chars)

    # Orbit rings, spores, and comet trails (Kg == 1)
    ring_chars = np.where(Lg > 0.55, "*", np.where(Lg > 0.28, "+", "·"))
    chars = np.where(Kg == 1, ring_chars, chars)

    # Disintegrating wind particles (Fg == True): turn into flying letters of "nature"
    chars = np.where(Fg, LETTERS[Pg % len(LETTERS)], chars)

    # Enhance edge contrast: bright white/cyan rim on letter outlines & bright mint rim on leaf outlines
    edge_boost = np.where(
        (Kg >= 20)[..., None],
        Cg * 1.35 + np.array([0.14, 0.18, 0.22], dtype=np.float32),
        Cg * 1.28 + np.array([0.05, 0.16, 0.09], dtype=np.float32),
    )
    colr = np.where(edge[..., None], edge_boost, Cg)
    return chars, colr, solid


def text_layer(t, gen, cols, cy_row):
    out = []
    blink = (t * 2.4) % 1.0 < 0.55
    c0 = cols // 2 - len(TYPED) // 2
    if t < 0.12:
        if blink:
            out.append(("_", cols // 2, cy_row, (160, 245, 195)))
    elif t < 0.34:
        n = int((t - 0.12) / 0.22 * len(TYPED)) + 1
        for i, chr_ in enumerate(TYPED[:n] + "_"):
            out.append((chr_, c0 + i, cy_row, (190, 255, 215)))
    elif t < 0.52:
        f = 1.0 - (t - 0.34) / 0.18
        for i, chr_ in enumerate(TYPED):
            if gen.random() < 0.6:
                chr_ = GLITCH[gen.integers(len(GLITCH))]
            if gen.random() < f:
                v = int(255 * f)
                out.append((chr_, c0 + i, cy_row, (int(v * 0.35), v, int(v * 0.62))))
    elif t > 8.85 and blink:
        out.append(("_", cols // 2, cy_row, (160, 245, 195)))
    return out


# ── 6. Mode A: Live Terminal 24-Bit TrueColor Renderer ──
def run_terminal_live():
    ref_files = sorted(glob.glob(f"{REF_DIR}/f_*.png"))
    if not ref_files:
        raise RuntimeError(f"No reference frames found in {REF_DIR}")
    total_ref = len(ref_files)
    typo_cloud = build_typography_3d_cloud(ref_files)

    term_size = shutil.get_terminal_size((130, 45))
    cols = max(70, term_size.columns - 2)
    rows = max(28, term_size.lines - 2)

    cw_t, ch_t = 10.0, 20.0
    w_px, h_px = cols * cw_t, rows * ch_t
    cy_px = h_px * 0.49
    scale_px = (h_px * 0.84) / 2.45

    msg_grid = np.array(
        [[MESSAGE[(r * cols + c) % len(MESSAGE)] for c in range(cols)] for r in range(rows)]
    )
    rng = np.random.default_rng(11)
    settle = 0.08 + rng.random((rows, cols)) * 0.20
    gen = np.random.default_rng(5)

    first_on = np.full((rows, cols), np.inf, dtype=np.float32)
    trail_history = []

    sys.stdout.write("\033[?25l\033[2J\033[H")
    sys.stdout.flush()

    start_time = time.perf_counter()
    last_t = 0.0

    try:
        while True:
            now = time.perf_counter()
            t = (now - start_time) % DURATION
            if t < last_t:
                first_on[:] = np.inf
                trail_history.clear()
            last_t = t

            t_vid = min(t, 6.98)
            ref_pos = (t_vid / 7.0) * (total_ref - 1)
            idx0 = min(int(ref_pos), total_ref - 1)
            ref_pil = Image.open(ref_files[idx0]).convert("RGB")

            res = rasterize_3d_scene(
                t,
                ref_pil,
                typo_cloud,
                trail_history,
                cols,
                rows,
                cw_t,
                ch_t,
                w_px,
                h_px,
                cy_px,
                scale_px,
            )

            char_buf = np.full((rows, cols), " ", dtype="<U1")
            rgb_buf = np.zeros((rows, cols, 3), dtype=np.uint8)

            if res is not None:
                Lg, Cg, Dg, Kg, Fg, Pg = res
                filled = Lg > 0.03
                chars, colr, solid = compose_ascii_characters(
                    Lg, Cg, Dg, Kg, Fg, Pg, msg_grid, cw_t, ch_t
                )

                if t < 5.0:
                    first_on[solid & np.isinf(first_on)] = t
                    first_on[~solid] = np.inf
                    glitching = solid & ((t - first_on) < settle)
                    colr = np.where(glitching[..., None], colr * 0.55 + 0.42, colr)
                else:
                    glitching = np.zeros_like(filled)

                char_buf = np.where(filled, chars, " ")
                if np.any(glitching):
                    gr, gc = np.nonzero(glitching)
                    for rr, cc in zip(gr.tolist(), gc.tolist()):
                        char_buf[rr, cc] = GLITCH[gen.integers(len(GLITCH))]

                rgb_buf = np.clip(colr * 255, 0, 255).astype(np.uint8)

            for chr_, cc, rr, rgb in text_layer(t, gen, cols, int(cy_px / ch_t)):
                if 0 <= rr < rows and 0 <= cc < cols:
                    char_buf[rr, cc] = chr_
                    rgb_buf[rr, cc] = rgb

            lines = ["\033[H"]
            for r in range(rows):
                row_str = []
                for c in range(cols):
                    ch_s = char_buf[r, c]
                    if ch_s == " ":
                        row_str.append(" ")
                    else:
                        rr, gg, bb = (
                            int(rgb_buf[r, c, 0]),
                            int(rgb_buf[r, c, 1]),
                            int(rgb_buf[r, c, 2]),
                        )
                        row_str.append(f"\033[38;2;{rr};{gg};{bb}m{ch_s}")
                row_str.append("\033[0m")
                lines.append("".join(row_str))

            lines.append(
                f"\033[38;2;80;220;150m  [3D ASCII ENGINE v3] nature_ascii.py | t={t:4.2f}s / {DURATION:.1f}s | Grid: {cols}x{rows} | Ctrl+C to quit\033[0m"
            )
            sys.stdout.write("\n".join(lines))
            sys.stdout.flush()

            elapsed = time.perf_counter() - now
            time.sleep(max(0.0, (1.0 / 35.0) - elapsed))
    except (KeyboardInterrupt, BrokenPipeError):
        pass
    finally:
        try:
            sys.stdout.write("\033[0m\033[?25h\n")
            sys.stdout.flush()
        except BrokenPipeError:
            pass


# ── 7. Mode B: Pygame Window / High-Detail 50 FPS Frame Recorder ──
def run_pygame_mode():
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
    record_mode = "--record" in sys.argv or "--headless" in sys.argv
    if record_mode or not os.environ.get("DISPLAY"):
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

    import pygame

    if record_mode:
        os.makedirs(OUT_DIR, exist_ok=True)
    ref_files = sorted(glob.glob(f"{REF_DIR}/f_*.png"))
    if not ref_files:
        raise RuntimeError(f"No reference frames found in {REF_DIR}")
    total_ref = len(ref_files)
    typo_cloud = build_typography_3d_cloud(ref_files)

    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("nature_ascii.py")
    font = pygame.font.SysFont(
        "consolas,menlo,dejavusansmono,liberationmono,couriernew", FONT_SIZE, bold=True
    )
    cw, ch = font.size("M")
    COLS, ROWS = W // cw, H // ch

    MSG_GRID = np.array(
        [[MESSAGE[(r * COLS + c) % len(MESSAGE)] for c in range(COLS)] for r in range(ROWS)]
    )
    rng = np.random.default_rng(11)
    SETTLE = 0.09 + rng.random((ROWS, COLS)) * 0.24
    gen = np.random.default_rng(5)

    first_on = np.full((ROWS, COLS), np.inf, dtype=np.float32)
    trail_history = []
    glyph_cache = {}

    def glyph(chr_, rgb):
        key = (chr_, rgb)
        s = glyph_cache.get(key)
        if s is None:
            s = font.render(chr_, True, rgb)
            glyph_cache[key] = s
        return s

    total_out_frames = int(DURATION * FPS_RECORD)
    if record_mode:
        print(
            f"Rendering {total_out_frames} frames at {W}x{H} ({COLS}x{ROWS} ASCII cells, FONT_SIZE={FONT_SIZE}, {FPS_RECORD} FPS)...",
            flush=True,
        )

    start_time = time.perf_counter()
    clock = pygame.time.Clock()
    frame = 0
    last_t = 0.0

    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                pygame.quit()
                return
            if e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE:
                start_time = time.perf_counter()
                first_on[:] = np.inf
                trail_history.clear()

        t = (frame / FPS_RECORD) if record_mode else ((time.perf_counter() - start_time) % DURATION)
        if t < last_t:
            first_on[:] = np.inf
            trail_history.clear()
        last_t = t

        t_vid = min(t, 6.98)
        ref_pos = (t_vid / 7.0) * (total_ref - 1)
        idx0 = min(int(ref_pos), total_ref - 1)
        idx1 = min(idx0 + 1, total_ref - 1)
        frac = ref_pos - idx0

        im0 = Image.open(ref_files[idx0]).convert("RGB")
        if idx1 != idx0 and frac > 0.01:
            im1 = Image.open(ref_files[idx1]).convert("RGB")
            ref_pil = Image.blend(im0, im1, frac)
        else:
            ref_pil = im0

        screen.fill(BG)
        blits = []

        res = rasterize_3d_scene(
            t, ref_pil, typo_cloud, trail_history, COLS, ROWS, cw, ch, W, H, CY, SCALE
        )
        if res is not None:
            Lg, Cg, Dg, Kg, Fg, Pg = res
            filled = Lg > 0.03
            chars, colr, solid = compose_ascii_characters(
                Lg, Cg, Dg, Kg, Fg, Pg, MSG_GRID, cw, ch
            )

            if t < 5.0:
                first_on[solid & np.isinf(first_on)] = t
                first_on[~solid] = np.inf
                glitching = solid & ((t - first_on) < SETTLE)
                colr = np.where(glitching[..., None], colr * 0.5 + 0.45, colr)
            else:
                glitching = np.zeros_like(filled)

            colr = (np.clip(colr, 0.0, 1.0) * 255 // 10 * 10).astype(int)
            rows_i, cols_i = np.nonzero(filled)
            for rr, cc in zip(rows_i.tolist(), cols_i.tolist()):
                chr_ = GLITCH[gen.integers(len(GLITCH))] if glitching[rr, cc] else str(chars[rr, cc])
                if chr_ == " ":
                    continue
                rgb = (int(colr[rr, cc, 0]), int(colr[rr, cc, 1]), int(colr[rr, cc, 2]))
                if rgb == (0, 0, 0):
                    continue
                blits.append((glyph(chr_, rgb), (cc * cw, rr * ch)))

        for chr_, cc, rr, rgb in text_layer(t, gen, COLS, int(CY / ch)):
            blits.append((glyph(chr_, rgb), (cc * cw, rr * ch)))

        screen.blits(blits, doreturn=False)

        # Controlled Dual-Pass Additive Bloom:
        # Attenuated slightly so the hollow letter counters ('a', 'u', 'e') and inter-letter gaps
        # remain 100% pitch-black and razor-sharp while radiating a colorful cyber-organic halo!
        for div, weight in ((6, 130), (18, 155)):
            small = pygame.transform.smoothscale(screen, (W // div, H // div))
            bloom_layer = pygame.transform.smoothscale(small, (W, H))
            bloom_layer.fill((weight, weight, weight), special_flags=pygame.BLEND_RGB_MULT)
            screen.blit(bloom_layer, (0, 0), special_flags=pygame.BLEND_ADD)

        pygame.display.flip()

        if record_mode:
            pygame.image.save(screen, f"{OUT_DIR}/f_{frame:04d}.png")
            if (frame + 1) % 60 == 0 or frame + 1 == total_out_frames:
                print(f"  -> Rendered frame {frame + 1}/{total_out_frames} ({t:.2f}s)", flush=True)
            if frame + 1 >= total_out_frames:
                pygame.quit()
                print("Done rendering 3D ASCII frames!", flush=True)
                return
        else:
            clock.tick(60)
        frame += 1


if __name__ == "__main__":
    if "--record" in sys.argv or "--window" in sys.argv:
        run_pygame_mode()
    else:
        run_terminal_live()
