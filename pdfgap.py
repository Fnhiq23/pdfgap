#!/usr/bin/env python3
"""pdfgap — per-page extraction triage for PDFs, before you chunk them.

A scanned page without a text layer extracts as an empty string while the
extractor still reports success. Chunked afterwards, the document looks
complete and quietly loses rows. pdfgap reports, page by page, which route
each page took (text layer / images only / nothing) and how many characters
came out, so the loss shows up as a visible gap instead of a shorter chunk.

Usage:
    python3 pdfgap.py report.pdf
    python3 pdfgap.py report.pdf --json
    python3 pdfgap.py report.pdf --strict      # exit 1 if any page needs OCR
    python3 pdfgap.py report.pdf --min-chars 40

Exit codes: 0 ok, 1 gaps found with --strict, 2 unreadable file.
"""
import argparse
import json
import sys

try:
    from pypdf import PdfReader
except ImportError:  # pragma: no cover
    sys.stderr.write("pdfgap needs pypdf: pip install pypdf\n")
    raise SystemExit(2)

DEFAULT_MIN_CHARS = 20


def _count_images(page):
    """Count image XObjects on a page without needing a rasterizer."""
    n = 0
    try:
        images = page.images
        n = len(images)
    except Exception:
        pass
    if n:
        return n
    try:
        res = page.get("/Resources")
        if res is None:
            return 0
        res = res.get_object()
        xobjects = res.get("/XObject")
        if xobjects is None:
            return 0
        for _, ref in xobjects.get_object().items():
            obj = ref.get_object()
            if obj.get("/Subtype") == "/Image":
                n += 1
    except Exception:
        pass
    return n


def classify(chars, images, min_chars):
    if chars >= min_chars:
        return "text"
    if images:
        return "image-only"      # has ink, no extractable text -> needs OCR
    return "blank"               # no text and no image: cover, divider, signature page


def analyze(path, min_chars=DEFAULT_MIN_CHARS):
    reader = PdfReader(path)
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        chars = len(text.strip())
        images = _count_images(page)
        pages.append({
            "page": i,
            "route": classify(chars, images, min_chars),
            "chars": chars,
            "images": images,
        })
    total = len(pages)
    gaps = [p for p in pages if p["route"] == "image-only"]
    blanks = [p for p in pages if p["route"] == "blank"]
    return {
        "file": path,
        "pages": total,
        "text_pages": sum(1 for p in pages if p["route"] == "text"),
        "image_only_pages": len(gaps),
        "blank_pages": len(blanks),
        "gap_ratio": round(len(gaps) / total, 3) if total else 0.0,
        "gaps": [p["page"] for p in gaps],
        "detail": pages,
    }


def render_table(report):
    head = f"{'page':>5}  {'route':<11} {'chars':>6} {'images':>6}"
    lines = [head, "-" * len(head)]
    for p in report["detail"]:
        lines.append(f"{p['page']:>5}  {p['route']:<11} {p['chars']:>6} {p['images']:>6}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Per-page extraction triage for PDFs.")
    ap.add_argument("pdf")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--strict", action="store_true", help="exit 1 when a page needs OCR")
    ap.add_argument("--min-chars", type=int, default=DEFAULT_MIN_CHARS,
                    help=f"characters below which a page counts as no text (default {DEFAULT_MIN_CHARS})")
    args = ap.parse_args(argv)

    try:
        report = analyze(args.pdf, args.min_chars)
    except Exception as exc:
        sys.stderr.write(f"pdfgap: cannot read {args.pdf}: {exc}\n")
        return 2

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_table(report))
        print()
        print(f"{report['file']}: {report['pages']} pages — "
              f"{report['text_pages']} text, {report['image_only_pages']} need OCR, "
              f"{report['blank_pages']} blank")
        if report["gaps"]:
            print(f"gap on page(s): {', '.join(str(n) for n in report['gaps'])}")

    if args.strict and report["gaps"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
