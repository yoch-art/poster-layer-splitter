#!/usr/bin/env python3
"""Build a layered PSD, composite preview, manifest and ZIP from aligned RGBA PNGs."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from PIL import Image


def natural_key(path: Path):
    parts = re.split(r"(\d+)", path.stem)
    return [int(p) if p.isdigit() else p.lower() for p in parts]


def find_imagemagick() -> str | None:
    return shutil.which("magick") or shutil.which("convert")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Assemble same-canvas transparent PNG layers into PSD + preview + ZIP."
    )
    parser.add_argument("input_dir", help="Folder containing aligned RGBA PNG layers")
    parser.add_argument("--out", default="poster-layer-output", help="Output directory")
    parser.add_argument("--name", default="poster_layers", help="Output base filename")
    args = parser.parse_args()

    input_dir = Path(args.input_dir).expanduser().resolve()
    out_dir = Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    pngs = sorted(
        [p for p in input_dir.glob("*.png") if p.is_file()],
        key=natural_key,
    )
    if not pngs:
        print("ERROR: no PNG files found.", file=sys.stderr)
        return 2

    images: list[tuple[Path, Image.Image]] = []
    canvas = None
    for p in pngs:
        im = Image.open(p)
        if im.mode != "RGBA":
            print(f"ERROR: {p.name} is {im.mode}; expected RGBA with alpha.", file=sys.stderr)
            return 2
        if canvas is None:
            canvas = im.size
        elif im.size != canvas:
            print(
                f"ERROR: canvas mismatch: {p.name} is {im.size}, expected {canvas}.",
                file=sys.stderr,
            )
            return 2
        images.append((p, im.copy()))

    assert canvas is not None
    width, height = canvas

    # Composite in file order: first layer is bottom, last layer is top.
    composite = Image.new("RGBA", canvas, (0, 0, 0, 0))
    for _, im in images:
        composite.alpha_composite(im)

    preview_path = out_dir / f"{args.name}_preview.png"
    composite.save(preview_path)

    manifest_path = out_dir / f"{args.name}_layers.txt"
    with manifest_path.open("w", encoding="utf-8") as f:
        f.write(f"Canvas: {width} x {height} px\n")
        f.write(f"Layer count: {len(images)}\n")
        f.write("Order: bottom to top\n\n")
        for i, (p, _) in enumerate(images, 1):
            f.write(f"{i:02d}. {p.stem}\n")

    magick = find_imagemagick()
    psd_path = out_dir / f"{args.name}.psd"
    if magick:
        cmd = [magick]
        for p, _ in images:
            cmd.extend(["(", str(p), "-set", "label", p.stem, ")"])
        cmd.extend(["-compress", "RLE", str(psd_path)])
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print("ERROR: ImageMagick PSD export failed:", file=sys.stderr)
            print(result.stderr[-4000:], file=sys.stderr)
            return result.returncode or 1
    else:
        print(
            "WARNING: ImageMagick not found; PSD was not created. "
            "Install ImageMagick and rerun. PNGs and preview are still packaged.",
            file=sys.stderr,
        )

    zip_path = out_dir / f"{args.name}_package.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p, _ in images:
            zf.write(p, arcname=f"PNG_layers/{p.name}")
        zf.write(preview_path, arcname=preview_path.name)
        zf.write(manifest_path, arcname=manifest_path.name)
        if psd_path.exists():
            zf.write(psd_path, arcname=psd_path.name)

    print(f"Canvas: {width} x {height}")
    print(f"Layers: {len(images)}")
    print(f"Preview: {preview_path}")
    print(f"Manifest: {manifest_path}")
    if psd_path.exists():
        print(f"PSD: {psd_path}")
    print(f"ZIP: {zip_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
