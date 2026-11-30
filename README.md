# 🌿 nature_ascii — 3D Procedural Botanical ASCII Animation Engine

![nature_ascii 3D Procedural ASCII Animation](assets/preview.gif)

An ultra-detailed, multi-colored **3D Procedural ASCII Animation Engine** built with `NumPy`, `SciPy`, `Pillow`, and `Pygame`. It renders a 9.2-second choreographed botanical logo reveal (`"nat"` / `"ure"`) with 3D parametric veined leaves, Blinn-Phong + Fresnel rim lighting, directional ASCII contour detection (`-`, `/`, `|`, `\`), iridescent light waves, bioluminescent firefly spores, and a 3D wind turbulence disintegration finale.

---

## ✨ Key Features

1. **5-Color Botanical 3D Parametric Leaves (3,456 vertices per leaf)**
   - Procedurally generated 3D leaf geometry (`U=72, V=48`) with a central midrib ridge, 5 pairs of diagonal lateral veins, dome curvature, and analytical 3D surface normals.
   - Five distinct multi-stop botanical color palettes (*Emerald*, *Mint-Cyan*, *Golden-Lime*, *Aqua-Teal*, and *Spring-Green*).
   - Dynamic 12-step luminance ramp (`.:;=+*xo%#&@`) with embedded `"nature "` message highlights and directional edge outlines.

2. **Crystal-Clear Separated 3D Typography (`"n a t"` / `"u r e"`)**
   - Binary erosion and explicit separation gutters ensure the 6 letters never merge together and inner letter counters (`a`, `u`, `e`) remain razor-sharp.
   - Euclidean Distance Transform (`scipy.ndimage.distance_transform_edt`) generates a smooth 3D rounded bevel heightfield and analytical normals for every letter stroke.
   - Staggered Z-depth planes per letter force the 2D depth-jump edge detector to trace complete `-`, `/`, `|`, `\` borders around each character while filling the bright interior core with its matching letter (`n`, `a`, `t`, `u`, `r`, `e`).
   - Animated diagonal iridescent shimmer wave sweeping across distinct per-letter tints.

3. **Rich Multi-Layered 3D Choreography (9.2s Full Cycle)**
   - **`0.0s – 0.5s` (Terminal Typing Intro)**: Blinking cursor types `nature()_` before shattering into a matrix glitch burst.
   - **`0.3s – 5.1s` (Orbital Leaf Dance & Comet Trails)**: 3D leaves orbit with prismatic rainbow comet wake trails and bioluminescent firefly spores in the background.
   - **`1.6s – 3.2s` (Counter-Rotating 3D Energy Rings)**: Emerald-cyan inner ring and dashed golden-amber outer ring.
   - **`4.9s – 5.8s` (Crown Lockup Harmonic Shockwave)**: Expanding golden-emerald ripple when the 3 crown leaves lock into place above `"nat"`.
   - **`5.0s – 7.3s` (Hero Showcase Hold)**: Gentle 3D breathing and dual-pass additive bloom.
   - **`7.35s – 9.2s` (3D Wind Disintegration Finale)**: Leaves and letters break apart into glowing letters of `"nature"` carried away by 3D wind turbulence.

4. **Dual Rendering Modes**
   - **Live 24-Bit TrueColor Terminal Mode**: Runs directly inside any modern terminal emulator using ANSI 24-bit RGB escape sequences (`\033[38;2;R;G;Bm`).
   - **Pygame Window & 50 FPS High-Resolution Recorder**: Renders at `1080x820` (`FONT_SIZE=8`) with controlled dual-pass additive bloom.

---

## 📂 Repository Structure

```text
.
├── nature_ascii.py       # Main 3D Procedural ASCII Animation Engine (Terminal + Pygame + Recorder)
├── nature_ascii.mp4      # Full-resolution 1080x820 50 FPS H.264 rendered animation
├── nature_ascii.gif      # High-resolution 50 FPS animated GIF export
├── assets/
│   └── preview.gif       # Optimized preview GIF for documentation
├── ref_frames/           # 60 FPS reference choreography frames (f_0001.png .. f_0420.png)
├── requirements.txt      # Python dependencies (numpy, scipy, Pillow, pygame)
└── LICENSE               # MIT License
```

---

## 🚀 Quick Start

### 1. Clone & Install Dependencies

```bash
git clone https://github.com/itscasaa/ascii-nature-animation.git
cd ascii-nature-animation
pip install -r requirements.txt
```

### 2. Run Live in Your Terminal (24-Bit TrueColor ANSI)

```bash
python3 nature_ascii.py
```
> Press `Ctrl+C` at any time to exit cleanly and restore your terminal cursor.

### 3. Run in an Interactive Pygame Window (60 FPS + Bloom)

```bash
python3 nature_ascii.py --window
```
> Press `SPACE` to restart the animation choreography, or `ESC` to quit.

### 4. Record High-Resolution 50 FPS Frames (`1080x820`)

```bash
python3 nature_ascii.py --record
```
This renders all 460 frames (`9.2s @ 50 FPS`) into `./ascii_frames/f_0000.png` through `f_0459.png` (works headlessly even without an X11/Wayland display). You can then encode them into an MP4 or GIF with `ffmpeg`:

```bash
ffmpeg -y -framerate 50 -i ascii_frames/f_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 16 nature_ascii.mp4
```

---

## 📜 License

Released under the [MIT License](LICENSE).
