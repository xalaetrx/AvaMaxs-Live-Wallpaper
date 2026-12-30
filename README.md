# AvaMax's Live Wallpaper

Interactive WebGL live wallpaper featuring 3D shell-POM parallax, isotropic fluid glitter ripples, optical micro-crystal & starburst sparkles, normal-mapped lighting with diamond jewelry fire, and self-contained standalone HTML builds.

## Standalone Versions (`1_Pack/`)

Each file below has all required textures embedded as base64 data URIs — open directly in any browser or wallpaper engine with no extra files or server needed:

- `1_Pack/blue.html` — Blue mode (no `Alt+click` needed)
- `1_Pack/black.html` — Black / dark mode (no `Alt+click` needed)
- `1_Pack/1.html` — Combined dual-mode edition (`Alt + click` in the top-right corner to toggle between Blue and Black modes)

## Source Files

- `1.html` — Source wallpaper engine loading the separate `WALLPAPER_*.jpg` texture maps
- `make_pack.py` — Bundles `1.html` and its texture maps into a single self-contained HTML inside `1_Pack/`
- `run_wallpaper.py` — Windows desktop live wallpaper runner (PySide6 + WorkerW embedding)
- `WALLPAPER_*.jpg` — Base color, dark mode, clean background plates, depth, normal, roughness, mask, and glitter maps
