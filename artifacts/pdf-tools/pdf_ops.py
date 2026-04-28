"""All PDF operations implemented in pure Python.

Libraries used:
- pypdf: merge / split / extract page operations
- pdf2image (poppler): render pages as PIL images for JPG export
- pdf2docx: convert PDF to editable .docx with layout retention
- python-pptx: build .pptx presentations from page images + text
- PyMuPDF (fitz): high-fidelity rendering, text extraction, and editing
  (annotations, drawings, image overlay, page rotation/reorder)
"""

from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass
from typing import Iterable

import fitz  # PyMuPDF
from pypdf import PdfReader, PdfWriter
from pdf2image import convert_from_bytes
from pdf2docx import Converter
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from PIL import Image


# ---------------------------------------------------------------------------
# Page-range parsing
# ---------------------------------------------------------------------------


def parse_page_ranges(spec: str, total_pages: int) -> list[list[int]]:
    """Parse a page range spec like ``"1-3, 4-5, 6-8"`` into groups of 1-based page
    numbers. Each comma-separated chunk becomes one output group."""
    if not spec or not spec.strip():
        raise ValueError("Page range cannot be empty.")
    groups: list[list[int]] = []
    for raw in spec.split(","):
        chunk = raw.strip()
        if not chunk:
            continue
        if "-" in chunk:
            start_s, end_s = chunk.split("-", 1)
            start = int(start_s)
            end = int(end_s)
        else:
            start = end = int(chunk)
        if start < 1 or end < 1 or start > end:
            raise ValueError(f"Invalid range '{chunk}'.")
        if end > total_pages:
            raise ValueError(
                f"Range '{chunk}' exceeds the document length ({total_pages} pages)."
            )
        groups.append(list(range(start, end + 1)))
    if not groups:
        raise ValueError("No valid ranges found.")
    return groups


def parse_page_list(spec: str, total_pages: int) -> list[int]:
    """Parse a page list spec like ``"1, 3, 5-7"`` into a flat ordered list of
    1-based page numbers (deduplicated, preserving first-seen order)."""
    flat: list[int] = []
    for group in parse_page_ranges(spec, total_pages):
        flat.extend(group)
    seen: set[int] = set()
    out: list[int] = []
    for n in flat:
        if n not in seen:
            out.append(n)
            seen.add(n)
    return out


# ---------------------------------------------------------------------------
# Merge
# ---------------------------------------------------------------------------


def merge_pdfs(files: Iterable[tuple[str, bytes]]) -> bytes:
    """Merge an ordered list of (name, bytes) PDFs into a single PDF."""
    writer = PdfWriter()
    for _name, data in files:
        reader = PdfReader(io.BytesIO(data))
        for page in reader.pages:
            writer.add_page(page)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


# ---------------------------------------------------------------------------
# Split
# ---------------------------------------------------------------------------


@dataclass
class SplitPart:
    name: str
    data: bytes
    pages: list[int]  # 1-based page numbers


def split_pdf(data: bytes, ranges_spec: str, base_name: str = "document") -> list[SplitPart]:
    reader = PdfReader(io.BytesIO(data))
    total = len(reader.pages)
    groups = parse_page_ranges(ranges_spec, total)
    parts: list[SplitPart] = []
    for idx, group in enumerate(groups, start=1):
        writer = PdfWriter()
        for page_num in group:
            writer.add_page(reader.pages[page_num - 1])
        buf = io.BytesIO()
        writer.write(buf)
        first = group[0]
        last = group[-1]
        suffix = f"{first}" if first == last else f"{first}-{last}"
        parts.append(
            SplitPart(
                name=f"{base_name}_part{idx}_pages_{suffix}.pdf",
                data=buf.getvalue(),
                pages=group,
            )
        )
    return parts


def parts_to_zip(parts: list[SplitPart]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for part in parts:
            zf.writestr(part.name, part.data)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Extract
# ---------------------------------------------------------------------------


def extract_pages(data: bytes, list_spec: str) -> bytes:
    reader = PdfReader(io.BytesIO(data))
    total = len(reader.pages)
    pages = parse_page_list(list_spec, total)
    writer = PdfWriter()
    for page_num in pages:
        writer.add_page(reader.pages[page_num - 1])
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


# ---------------------------------------------------------------------------
# PDF -> JPG
# ---------------------------------------------------------------------------


def pdf_to_jpg_zip(data: bytes, dpi: int = 200, base_name: str = "page") -> bytes:
    """Render every page to a high-quality JPG and bundle into a ZIP."""
    images = convert_from_bytes(data, dpi=dpi, fmt="jpeg")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for i, img in enumerate(images, start=1):
            jpg = io.BytesIO()
            img.convert("RGB").save(jpg, format="JPEG", quality=92)
            zf.writestr(f"{base_name}_{i:03d}.jpg", jpg.getvalue())
    return buf.getvalue()


def first_page_preview(data: bytes, dpi: int = 100) -> Image.Image:
    images = convert_from_bytes(data, dpi=dpi, fmt="png", first_page=1, last_page=1)
    return images[0]


# ---------------------------------------------------------------------------
# PDF -> Word (.docx) — keeps real editable text and layout
# ---------------------------------------------------------------------------


def pdf_to_docx(data: bytes) -> bytes:
    """Convert PDF to .docx using pdf2docx, which preserves text, fonts, and
    layout (no images of pages)."""
    in_buf = io.BytesIO(data)
    out_buf = io.BytesIO()
    cv = Converter(stream=in_buf)
    try:
        cv.convert(out_buf, start=0, end=None)
    finally:
        cv.close()
    return out_buf.getvalue()


# ---------------------------------------------------------------------------
# PDF -> PowerPoint (.pptx) — every page becomes a slide
# ---------------------------------------------------------------------------


def pdf_to_pptx(data: bytes, dpi: int = 150) -> bytes:
    """Each PDF page becomes a slide. We render the page as a high-quality
    image to keep the visual fidelity, then add the extracted text as
    transparent editable text boxes overlapping the rendered text."""
    doc = fitz.open(stream=data, filetype="pdf")
    prs = Presentation()

    if doc.page_count > 0:
        first = doc.load_page(0)
        rect = first.rect
        slide_w = Inches(rect.width / 72)
        slide_h = Inches(rect.height / 72)
        prs.slide_width = slide_w
        prs.slide_height = slide_h

    blank_layout = prs.slide_layouts[6]

    for page in doc:
        slide = prs.slides.add_slide(blank_layout)
        zoom = dpi / 72.0
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        img_bytes = pix.tobytes("png")

        slide_w_in = page.rect.width / 72
        slide_h_in = page.rect.height / 72
        slide.shapes.add_picture(
            io.BytesIO(img_bytes),
            Inches(0),
            Inches(0),
            width=Inches(slide_w_in),
            height=Inches(slide_h_in),
        )

        # Add invisible-ish editable text boxes over each text span.
        text_dict = page.get_text("dict")
        for block in text_dict.get("blocks", []):
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    text = (span.get("text") or "").strip()
                    if not text:
                        continue
                    bbox = span["bbox"]  # x0,y0,x1,y1 in PDF points
                    left = Inches(bbox[0] / 72)
                    top = Inches(bbox[1] / 72)
                    width = Inches(max((bbox[2] - bbox[0]) / 72, 0.2))
                    height = Inches(max((bbox[3] - bbox[1]) / 72, 0.15))
                    txbox = slide.shapes.add_textbox(left, top, width, height)
                    tf = txbox.text_frame
                    tf.margin_left = Emu(0)
                    tf.margin_right = Emu(0)
                    tf.margin_top = Emu(0)
                    tf.margin_bottom = Emu(0)
                    p = tf.paragraphs[0]
                    run = p.add_run()
                    run.text = text
                    run.font.size = Pt(max(span.get("size", 10), 6))

    out = io.BytesIO()
    prs.save(out)
    doc.close()
    return out.getvalue()


# ---------------------------------------------------------------------------
# Edit PDF — annotations, page operations
# ---------------------------------------------------------------------------


def render_page_preview(data: bytes, page_index: int, dpi: int = 130) -> Image.Image:
    doc = fitz.open(stream=data, filetype="pdf")
    page = doc.load_page(page_index)
    zoom = dpi / 72.0
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    doc.close()
    return img


def get_page_size(data: bytes, page_index: int) -> tuple[float, float]:
    doc = fitz.open(stream=data, filetype="pdf")
    page = doc.load_page(page_index)
    w, h = page.rect.width, page.rect.height
    doc.close()
    return w, h


def apply_edits(
    data: bytes,
    page_order: list[int],          # final order of original 0-based page indices
    deleted: set[int],              # original 0-based indices to drop
    rotations: dict[int, int],      # original 0-based index -> degrees (0/90/180/270)
    annotations: dict[int, list[dict]],  # original 0-based index -> list of annos in PDF coords
) -> bytes:
    """Build a new PDF by:
      1. Copying the requested original pages in the given order (skipping deleted).
      2. Applying rotation per page.
      3. Drawing each annotation onto its page.

    Annotation dicts (coords in PDF points, origin top-left):
      {type: "text", x, y, text, size, color: [r,g,b]}
      {type: "rect", x, y, w, h, color, fill (bool)}
      {type: "line", x1, y1, x2, y2, color, width}
      {type: "draw", points: [[x,y],...], color, width}
      {type: "image", x, y, w, h, bytes}
    """
    src = fitz.open(stream=data, filetype="pdf")
    dst = fitz.open()

    final_order = [i for i in page_order if i not in deleted]
    for orig_idx in final_order:
        dst.insert_pdf(src, from_page=orig_idx, to_page=orig_idx)

    for new_idx, orig_idx in enumerate(final_order):
        page = dst.load_page(new_idx)
        rot = rotations.get(orig_idx, 0) % 360
        if rot:
            page.set_rotation((page.rotation + rot) % 360)

        for anno in annotations.get(orig_idx, []):
            t = anno["type"]
            color = anno.get("color", [0, 0, 0])
            color_t = (color[0], color[1], color[2])
            if t == "text":
                page.insert_text(
                    fitz.Point(anno["x"], anno["y"] + anno.get("size", 14)),
                    anno["text"],
                    fontsize=anno.get("size", 14),
                    color=color_t,
                    fontname="helv",
                )
            elif t == "rect":
                rect = fitz.Rect(
                    anno["x"], anno["y"], anno["x"] + anno["w"], anno["y"] + anno["h"]
                )
                if anno.get("fill"):
                    page.draw_rect(rect, color=color_t, fill=color_t, fill_opacity=0.3, width=1.2)
                else:
                    page.draw_rect(rect, color=color_t, width=1.5)
            elif t == "line":
                page.draw_line(
                    fitz.Point(anno["x1"], anno["y1"]),
                    fitz.Point(anno["x2"], anno["y2"]),
                    color=color_t,
                    width=anno.get("width", 2),
                )
            elif t == "draw":
                pts = anno.get("points", [])
                for i in range(1, len(pts)):
                    p1 = fitz.Point(pts[i - 1][0], pts[i - 1][1])
                    p2 = fitz.Point(pts[i][0], pts[i][1])
                    page.draw_line(p1, p2, color=color_t, width=anno.get("width", 2))
            elif t == "image":
                rect = fitz.Rect(
                    anno["x"], anno["y"], anno["x"] + anno["w"], anno["y"] + anno["h"]
                )
                page.insert_image(rect, stream=anno["bytes"])

    out = dst.tobytes()
    dst.close()
    src.close()
    return out


# ---------------------------------------------------------------------------
# Color helpers
# ---------------------------------------------------------------------------


HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")


def hex_to_rgb01(hex_str: str) -> list[float]:
    m = HEX_RE.match(hex_str.strip())
    if not m:
        return [0.0, 0.0, 0.0]
    h = m.group(1)
    return [int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255]
