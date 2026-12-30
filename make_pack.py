#!/usr/bin/env python3
"""
make_pack.py - bundle 1.html + its map images into ONE self-contained file.

Put this script in the same folder as 1.html and the WALLPAPER_*.jpg files, then run:

    python make_pack.py

Result:   1_Pack/1.html     (images embedded inside, works anywhere: CodePen, Gist, file://, ...)

Your original files are never modified or deleted.

Options:
    python make_pack.py --html other.html        use a different html file
    python make_pack.py --out MyPack             use a different output folder
    python make_pack.py --max-width 2048         downscale big images first (needs: pip install pillow)
    python make_pack.py --quality 90             JPEG quality used together with --max-width (default 92)
    python make_pack.py --copy-images            also copy the original images into the pack folder
"""
import argparse
import base64
import io
import mimetypes
import re
import shutil
import sys
from pathlib import Path


def read_image_bytes(path: Path, max_width, quality):
    """Return (bytes, mime). Lossless passthrough unless --max-width is given."""
    mime = mimetypes.guess_type(path.name)[0] or "image/jpeg"
    data = path.read_bytes()
    if not max_width:
        return data, mime
    try:
        from PIL import Image
    except ImportError:
        sys.exit("--max-width needs Pillow:  pip install pillow")
    img = Image.open(io.BytesIO(data))
    if img.width <= max_width:
        return data, mime
    h = round(img.height * max_width / img.width)
    img = img.convert("RGB").resize((max_width, h), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=quality, optimize=True)
    return buf.getvalue(), "image/jpeg"


def main():
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default="1.html")
    ap.add_argument("--out", default="1_Pack")
    ap.add_argument("--max-width", type=int, default=0)
    ap.add_argument("--quality", type=int, default=92)
    ap.add_argument("--copy-images", action="store_true")
    args = ap.parse_args()

    html_path = here / args.html
    if not html_path.exists():
        sys.exit(f"Can't find {html_path}")
    html = html_path.read_text(encoding="utf-8")

    # 1) read the file names from CFG.files in the html
    m = re.search(r"files\s*:\s*\{(.*?)\}", html, re.S)
    if not m:
        sys.exit("Couldn't find the 'files: { ... }' block in the html.")
    entries = re.findall(r"(\w+)\s*:\s*'([^']+)'", m.group(1))
    if not entries:
        sys.exit("No image entries found inside CFG.files.")

    # case-insensitive lookup of the files in this folder
    on_disk = {p.name.lower(): p for p in here.iterdir() if p.is_file()}

    # 2) encode every image
    embedded_lines, missing, total = [], [], 0
    used = []
    for key, name in entries:
        p = on_disk.get(name.lower())
        if not p:
            missing.append(name)
            continue
        data, mime = read_image_bytes(p, args.max_width, args.quality)
        total += len(data)
        used.append(p)
        b64 = base64.b64encode(data).decode("ascii")
        embedded_lines.append(f"    {key}: 'data:{mime};base64,{b64}'")
        print(f"  packed {p.name:32s} {len(data) / 1024:9.0f} KB")
    if missing:
        sys.exit("Missing image(s) next to the html:\n  " + "\n  ".join(missing))

    # 3) patch the html (keeps the original file names in CFG.files for the picker fallback)
    embedded_block = "  embedded: {\n" + ",\n".join(embedded_lines) + "\n  },\n"
    if "const CFG = {" not in html:
        sys.exit("Couldn't find 'const CFG = {' in the html.")
    html = html.replace("const CFG = {", "const CFG = {\n" + embedded_block, 1)

    old_src = "img.src = filename;"
    if html.count(old_src) != 1:
        sys.exit(f"Expected exactly one '{old_src}' in the html, found {html.count(old_src)}.")
    html = html.replace(
        old_src,
        "img.src = (CFG.embedded && CFG.embedded[key]) || filename;",
        1,
    )

    # 4) write the pack (originals untouched)
    out_dir = here / args.out
    out_dir.mkdir(exist_ok=True)
    out_html = out_dir / html_path.name
    out_html.write_text(html, encoding="utf-8")
    if args.copy_images:
        for p in used:
            shutil.copy2(p, out_dir / p.name)

    mb = out_html.stat().st_size / (1024 * 1024)
    print(f"\nDone -> {out_html}  ({mb:.1f} MB, images embedded: {total / (1024 * 1024):.1f} MB raw)")
    if mb > 8:
        print("Tip: that's big for CodePen/Gist. Try:  python make_pack.py --max-width 2048")


if __name__ == "__main__":
    main()
