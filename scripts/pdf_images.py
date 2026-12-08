#!/usr/bin/env python3
"""Render PDF page images and crops. Never extract source text or run OCR."""
import argparse
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import pymupdf


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pages(spec, count):
    if spec is None:
        return range(1, count + 1)
    result = set()
    for term in spec.split(","):
        bounds = term.strip().split("-")
        require(len(bounds) in (1, 2) and all(s.strip().isdigit() for s in bounds),
                f"Invalid page selection: {term!r}")
        first, last = int(bounds[0]), int(bounds[-1])
        require(1 <= first <= last <= count, f"Page range outside 1..{count}: {term}")
        result.update(range(first, last + 1))
    require(result, "Empty page selection")
    return sorted(result)


def rectangle(value, page):
    coords = [float(s) for s in value.split(",")]
    require(len(coords) == 4 and all(math.isfinite(x) for x in coords),
            "Rectangle needs four finite coordinates")
    x0, y0, x1, y1 = coords
    r = page.rect
    require(r.x0 <= x0 < x1 <= r.x1 and r.y0 <= y0 < y1 <= r.y1,
            f"Rectangle must have positive area inside {tuple(r)}")
    return coords


def save_image(page, source, source_hash, physical, bbox, dpi, out):
    require(out.suffix.lower() == ".png", "Output must be a PNG file")
    sidecar = out.with_suffix(".json")
    require(source not in (out.resolve(), sidecar.resolve()), "Cannot overwrite the source PDF")
    require(not out.is_symlink() and not sidecar.is_symlink(), "Output symlinks are not supported")
    expected = {
        "source_sha256": source_hash,
        "physical_page": physical,
        "bbox": bbox,
        "dpi": dpi,
        "rotation": page.rotation,
        "renderer": f"PyMuPDF {pymupdf.VersionBind}",
    }
    if out.exists() or sidecar.exists():
        require(out.is_file() and sidecar.is_file(), f"Incomplete or unrelated output pair: {out}")
        old = json.loads(sidecar.read_text(encoding="utf-8"))
        require(isinstance(old, dict) and all(old.get(k) == v for k, v in expected.items())
                and old.get("image_sha256") == digest(out),
                f"Stale, changed or conflicting output: {out}; use a new output path")
        print(f"REUSE {out} (matching source, parameters and image hash; not a visual review)")
        return
    pix = page.get_pixmap(clip=pymupdf.Rect(bbox), dpi=dpi, colorspace=pymupdf.csRGB, alpha=False)
    require(pix.width > 0 and pix.height > 0, "Rendering produced an empty image")
    out.parent.mkdir(parents=True, exist_ok=True)
    created = []
    try:
        # Exclusive creation prevents accidental overwrites, including between concurrent runs.
        with out.open("xb") as stream:
            created.append(out)
            stream.write(pix.tobytes("png"))
        metadata = dict(expected, source_file=str(source), image_file=out.name,
                        image_sha256=digest(out), pixel_width=pix.width, pixel_height=pix.height,
                        created_at=datetime.now(timezone.utc).isoformat())
        with sidecar.open("x", encoding="utf-8") as stream:
            created.append(sidecar)
            json.dump(metadata, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    except Exception:
        for path in reversed(created):
            path.unlink(missing_ok=True)
        raise
    print(f"SAVED {out} {pix.width}x{pix.height}px; physical page {physical}; bbox={bbox}")


def run(args):
    source = Path(args.pdf).resolve()
    require(source.is_file(), f"Missing PDF: {source}")
    source_hash = digest(source)
    with pymupdf.open(source) as doc:
        require(doc.is_pdf and not doc.needs_pass and doc.page_count > 0,
                "Input must be a readable nonempty PDF; unlock encrypted input separately")
        if args.command == "info":
            layouts = []
            for n, page in enumerate(doc, 1):
                geometry = {"width_pt": page.rect.width, "height_pt": page.rect.height,
                            "rotation": page.rotation}
                if layouts and all(layouts[-1][k] == v for k, v in geometry.items()):
                    layouts[-1]["last_page"] = n
                else:
                    layouts.append(dict(geometry, first_page=n, last_page=n))
            print(json.dumps({"source_file": str(source), "source_sha256": source_hash,
                              "page_count": doc.page_count, "layouts": layouts},
                             ensure_ascii=False, indent=2))
            return
        require(args.dpi > 0, "DPI must be positive")
        if args.command == "render":
            out = Path(args.out)
            require(out.resolve() != source and not out.is_file(), "Output must be a directory")
            for n in pages(args.pages, doc.page_count):
                page = doc[n - 1]
                save_image(page, source, source_hash, n, list(page.rect), args.dpi,
                           out / f"p{n:04d}.png")
        else:
            require(1 <= args.page <= doc.page_count, f"Page must be in 1..{doc.page_count}")
            page = doc[args.page - 1]
            save_image(page, source, source_hash, args.page, rectangle(args.rect, page),
                       args.dpi, Path(args.out))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    info = sub.add_parser("info", help="Print source hash and grouped page geometry as JSON")
    info.add_argument("pdf")
    render = sub.add_parser("render", help="Render full pages, selected by 1-based physical page")
    render.add_argument("pdf")
    render.add_argument("--pages", help="For example 1-3,5; omit to render every page")
    render.add_argument("--out", required=True)
    render.add_argument("--dpi", type=int, default=150)
    crop = sub.add_parser("crop", help="Crop in rotated visual page coordinates (PDF points)")
    crop.add_argument("pdf")
    crop.add_argument("--page", required=True, type=int)
    crop.add_argument("--rect", required=True, help="x0,y0,x1,y1, top-left origin, 72 points/inch")
    crop.add_argument("--out", required=True)
    crop.add_argument("--dpi", type=int, default=300)
    args = parser.parse_args()
    try:
        run(args)
    except (ValueError, OSError, RuntimeError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
