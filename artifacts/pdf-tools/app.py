"""PDF Tools — fully Python (Streamlit) web app.

All PDF operations are implemented in Python using:
  pypdf, pdf2image, pdf2docx, python-pptx, PyMuPDF (fitz), and Pillow.
"""

from __future__ import annotations

import io
import os
from pathlib import Path

import streamlit as st
from PIL import Image

import pdf_ops as ops


st.set_page_config(
    page_title="PDF Tools",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)


TOOLS = {
    "Home": "🏠",
    "Merge PDF": "🧩",
    "Split PDF": "✂️",
    "Extract Pages": "📑",
    "PDF to JPG": "🖼️",
    "PDF to Word": "📝",
    "PDF to PowerPoint": "📊",
    "Edit PDF": "🖊️",
}


def sidebar_navigation() -> str:
    st.sidebar.title("PDF Tools")
    st.sidebar.caption("Every tool you need to work with PDFs — built fully in Python.")
    choice = st.sidebar.radio(
        "Choose a tool",
        list(TOOLS.keys()),
        format_func=lambda x: f"{TOOLS[x]}  {x}",
        label_visibility="collapsed",
    )
    st.sidebar.divider()
    st.sidebar.markdown(
        "Built with **Streamlit · pypdf · pdf2image · pdf2docx · python-pptx · PyMuPDF · Pillow**."
    )
    return choice


# ---------------------------------------------------------------------------
# Home
# ---------------------------------------------------------------------------


def render_home():
    st.title("📄 PDF Tools")
    st.subheader("Every tool you need to work with PDFs in one place")
    st.write(
        "Merge, split, extract, convert, and edit PDFs — all powered by pure Python "
        "libraries. Pick a tool from the sidebar to get started."
    )

    cols = st.columns(3)
    cards = [
        ("🧩 Merge PDF", "Combine several PDFs into one in any order."),
        ("✂️ Split PDF", "Split a PDF into multiple files by page ranges."),
        ("📑 Extract Pages", "Pick specific pages and save them as a new PDF."),
        ("🖼️ PDF to JPG", "Convert each page to a high-quality JPG image."),
        ("📝 PDF to Word", "Convert PDF to an editable .docx with real text."),
        ("📊 PDF to PowerPoint", "Turn each page into an editable slide."),
        ("🖊️ Edit PDF", "Add text, draw, highlight, place images, and reorder pages."),
    ]
    for i, (title, desc) in enumerate(cards):
        with cols[i % 3]:
            with st.container(border=True):
                st.markdown(f"**{title}**")
                st.caption(desc)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _show_first_page_preview(pdf_bytes: bytes, label: str = "Preview of first page"):
    try:
        img = ops.first_page_preview(pdf_bytes, dpi=80)
        st.caption(label)
        st.image(img, width=260)
    except Exception:
        pass


def _safe_name(filename: str) -> str:
    return Path(filename).stem


# ---------------------------------------------------------------------------
# Merge
# ---------------------------------------------------------------------------


def render_merge():
    st.header("🧩 Merge PDF")
    st.write("Combine multiple PDF files into a single document.")

    uploaded = st.file_uploader(
        "Select PDF files",
        type=["pdf"],
        accept_multiple_files=True,
        key="merge_uploader",
    )

    if not uploaded:
        st.info("Upload two or more PDFs to merge them.")
        return

    # De-duplicate by (name, size). Streamlit returns each file once per upload —
    # so the "double-add" bug from the original prompt is naturally avoided.
    seen: set[tuple[str, int]] = set()
    files: list = []
    for f in uploaded:
        key = (f.name, f.size)
        if key in seen:
            continue
        seen.add(key)
        files.append(f)

    st.caption(f"{len(files)} file(s) selected.")

    # Allow reordering via a numeric position selector for each file.
    order_state_key = "merge_order"
    if order_state_key not in st.session_state or set(st.session_state[order_state_key]) != set(
        f.name for f in files
    ):
        st.session_state[order_state_key] = [f.name for f in files]

    name_to_file = {f.name: f for f in files}
    ordered_names = [n for n in st.session_state[order_state_key] if n in name_to_file]
    for f in files:
        if f.name not in ordered_names:
            ordered_names.append(f.name)
    st.session_state[order_state_key] = ordered_names

    st.write("**Order**")
    for idx, name in enumerate(list(ordered_names)):
        c1, c2, c3, c4 = st.columns([6, 1, 1, 1])
        c1.write(f"{idx + 1}. {name}")
        if c2.button("⬆️", key=f"up_{name}", disabled=idx == 0):
            new = list(ordered_names)
            new[idx - 1], new[idx] = new[idx], new[idx - 1]
            st.session_state[order_state_key] = new
            st.rerun()
        if c3.button("⬇️", key=f"down_{name}", disabled=idx == len(ordered_names) - 1):
            new = list(ordered_names)
            new[idx + 1], new[idx] = new[idx], new[idx + 1]
            st.session_state[order_state_key] = new
            st.rerun()
        if c4.button("✖", key=f"del_{name}"):
            new = [n for n in ordered_names if n != name]
            st.session_state[order_state_key] = new
            st.rerun()

    if len(files) < 2:
        st.warning("Add at least two PDFs to merge.")
        return

    if st.button("Merge PDFs", type="primary"):
        with st.status("Merging...", expanded=False) as status:
            try:
                payload = [(name, name_to_file[name].getvalue()) for name in ordered_names]
                merged = ops.merge_pdfs(payload)
                status.update(label="Merged successfully!", state="complete")
                st.success("Merge complete.")
                _show_first_page_preview(merged)
                st.download_button(
                    "Download merged PDF",
                    data=merged,
                    file_name="merged.pdf",
                    mime="application/pdf",
                    type="primary",
                )
            except Exception as e:
                status.update(label="Failed", state="error")
                st.error(f"Could not merge: {e}")


# ---------------------------------------------------------------------------
# Split
# ---------------------------------------------------------------------------


def render_split():
    st.header("✂️ Split PDF")
    st.write("Split a PDF into multiple files using page ranges (e.g. ``1-3, 4-5, 6-8``).")

    file = st.file_uploader("Select a PDF file", type=["pdf"], key="split_uploader")
    if not file:
        return

    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(file.getvalue()))
        total = len(reader.pages)
    except Exception as e:
        st.error(f"Could not read PDF: {e}")
        return

    st.caption(f"This PDF has {total} page(s).")
    spec = st.text_input("Page ranges", value=f"1-{total}", key="split_spec")

    if st.button("Split PDF", type="primary"):
        with st.status("Splitting...", expanded=False) as status:
            try:
                parts = ops.split_pdf(file.getvalue(), spec, base_name=_safe_name(file.name))
                status.update(label=f"Created {len(parts)} part(s).", state="complete")
                st.success(f"Created {len(parts)} part(s).")
                zip_bytes = ops.parts_to_zip(parts)
                st.download_button(
                    "Download all as ZIP",
                    data=zip_bytes,
                    file_name=f"{_safe_name(file.name)}_split.zip",
                    mime="application/zip",
                    type="primary",
                )
                st.write("**Or download individually:**")
                for p in parts:
                    st.download_button(
                        f"⬇️ {p.name}  (pages {p.pages[0]}–{p.pages[-1]})",
                        data=p.data,
                        file_name=p.name,
                        mime="application/pdf",
                        key=f"dl_{p.name}",
                    )
            except Exception as e:
                status.update(label="Failed", state="error")
                st.error(f"Could not split: {e}")


# ---------------------------------------------------------------------------
# Extract
# ---------------------------------------------------------------------------


def render_extract():
    st.header("📑 Extract Pages")
    st.write("Pick specific page numbers (e.g. ``1, 3, 5-7``) and download them as a single new PDF.")

    file = st.file_uploader("Select a PDF file", type=["pdf"], key="extract_uploader")
    if not file:
        return

    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(file.getvalue()))
        total = len(reader.pages)
    except Exception as e:
        st.error(f"Could not read PDF: {e}")
        return

    st.caption(f"This PDF has {total} page(s).")
    spec = st.text_input("Pages to extract", value="1", key="extract_spec")

    if st.button("Extract pages", type="primary"):
        with st.status("Extracting...", expanded=False) as status:
            try:
                out = ops.extract_pages(file.getvalue(), spec)
                status.update(label="Done.", state="complete")
                st.success("Pages extracted.")
                _show_first_page_preview(out)
                st.download_button(
                    "Download extracted PDF",
                    data=out,
                    file_name=f"{_safe_name(file.name)}_extracted.pdf",
                    mime="application/pdf",
                    type="primary",
                )
            except Exception as e:
                status.update(label="Failed", state="error")
                st.error(f"Could not extract: {e}")


# ---------------------------------------------------------------------------
# PDF -> JPG
# ---------------------------------------------------------------------------


def render_pdf_to_jpg():
    st.header("🖼️ PDF to JPG")
    st.write("Convert every page of your PDF to a high-quality JPG.")

    file = st.file_uploader("Select a PDF file", type=["pdf"], key="jpg_uploader")
    if not file:
        return

    dpi = st.slider("Image quality (DPI)", min_value=72, max_value=300, value=200, step=10)

    if st.button("Convert to JPG", type="primary"):
        with st.status("Rendering pages...", expanded=False) as status:
            try:
                zip_bytes = ops.pdf_to_jpg_zip(
                    file.getvalue(), dpi=dpi, base_name=_safe_name(file.name)
                )
                status.update(label="Done.", state="complete")
                st.success("Pages converted to JPG.")
                _show_first_page_preview(file.getvalue(), label="First page preview")
                st.download_button(
                    "Download all JPGs (ZIP)",
                    data=zip_bytes,
                    file_name=f"{_safe_name(file.name)}_images.zip",
                    mime="application/zip",
                    type="primary",
                )
            except Exception as e:
                status.update(label="Failed", state="error")
                st.error(f"Could not convert: {e}")


# ---------------------------------------------------------------------------
# PDF -> Word
# ---------------------------------------------------------------------------


def render_pdf_to_word():
    st.header("📝 PDF to Word")
    st.write(
        "Convert your PDF to a fully editable Word (.docx) file. Text, fonts, "
        "and layout are preserved as much as possible — pages are not flattened "
        "into images."
    )

    file = st.file_uploader("Select a PDF file", type=["pdf"], key="word_uploader")
    if not file:
        return

    if st.button("Convert to Word", type="primary"):
        with st.status("Converting (this may take a moment)...", expanded=False) as status:
            try:
                docx = ops.pdf_to_docx(file.getvalue())
                status.update(label="Done.", state="complete")
                st.success("Conversion complete. The text in the Word file is fully editable.")
                st.download_button(
                    "Download Word document",
                    data=docx,
                    file_name=f"{_safe_name(file.name)}.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    type="primary",
                )
            except Exception as e:
                status.update(label="Failed", state="error")
                st.error(f"Could not convert: {e}")


# ---------------------------------------------------------------------------
# PDF -> PowerPoint
# ---------------------------------------------------------------------------


def render_pdf_to_pptx():
    st.header("📊 PDF to PowerPoint")
    st.write(
        "Convert your PDF to PowerPoint (.pptx). Each page becomes its own slide "
        "with the original page rendered as a background plus the extracted text "
        "added as editable text boxes."
    )

    file = st.file_uploader("Select a PDF file", type=["pdf"], key="pptx_uploader")
    if not file:
        return

    dpi = st.slider("Slide background quality (DPI)", min_value=100, max_value=250, value=150, step=10)

    if st.button("Convert to PowerPoint", type="primary"):
        with st.status("Building slides...", expanded=False) as status:
            try:
                pptx = ops.pdf_to_pptx(file.getvalue(), dpi=dpi)
                status.update(label="Done.", state="complete")
                st.success("Conversion complete.")
                st.download_button(
                    "Download PowerPoint",
                    data=pptx,
                    file_name=f"{_safe_name(file.name)}.pptx",
                    mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
                    type="primary",
                )
            except Exception as e:
                status.update(label="Failed", state="error")
                st.error(f"Could not convert: {e}")


# ---------------------------------------------------------------------------
# Edit PDF
# ---------------------------------------------------------------------------


def _ensure_edit_state(pdf_bytes: bytes):
    """Initialise edit-mode state when a PDF is loaded."""
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(pdf_bytes))
    n = len(reader.pages)
    st.session_state["edit_pdf_bytes"] = pdf_bytes
    st.session_state["edit_total"] = n
    st.session_state["edit_order"] = list(range(n))
    st.session_state["edit_deleted"] = set()
    st.session_state["edit_rotations"] = {i: 0 for i in range(n)}
    st.session_state["edit_annotations"] = {i: [] for i in range(n)}
    st.session_state["edit_current"] = 0


def render_edit():
    st.header("🖊️ Edit PDF")
    st.write(
        "Add text, draw, highlight, place images, rotate, delete, and reorder pages — "
        "then save your changes as a new PDF."
    )

    file = st.file_uploader("Select a PDF file", type=["pdf"], key="edit_uploader")
    if file is None:
        st.session_state.pop("edit_pdf_bytes", None)
        return

    incoming = file.getvalue()
    if st.session_state.get("edit_source_name") != file.name or st.session_state.get(
        "edit_pdf_bytes"
    ) != incoming:
        st.session_state["edit_source_name"] = file.name
        _ensure_edit_state(incoming)

    pdf_bytes: bytes = st.session_state["edit_pdf_bytes"]
    total: int = st.session_state["edit_total"]
    order: list[int] = st.session_state["edit_order"]
    deleted: set[int] = st.session_state["edit_deleted"]
    rotations: dict[int, int] = st.session_state["edit_rotations"]
    annotations: dict[int, list[dict]] = st.session_state["edit_annotations"]

    left, right = st.columns([1, 3])

    # ---------------- Pages sidebar ----------------
    with left:
        st.subheader("Pages")
        for new_pos, orig_idx in enumerate(list(order)):
            is_deleted = orig_idx in deleted
            with st.container(border=True):
                label = f"Page {new_pos + 1}" + (" — deleted" if is_deleted else "")
                st.caption(label)
                try:
                    img = ops.render_page_preview(pdf_bytes, orig_idx, dpi=60)
                    if rotations.get(orig_idx, 0):
                        img = img.rotate(-rotations[orig_idx], expand=True)
                    if is_deleted:
                        img = img.convert("RGBA")
                        overlay = Image.new("RGBA", img.size, (255, 0, 0, 60))
                        img = Image.alpha_composite(img, overlay)
                    st.image(img, width=130)
                except Exception:
                    st.write("(preview unavailable)")

                c1, c2, c3, c4, c5 = st.columns(5)
                if c1.button("↻", key=f"rot_{orig_idx}", help="Rotate 90°"):
                    rotations[orig_idx] = (rotations.get(orig_idx, 0) + 90) % 360
                    st.rerun()
                if c2.button("⬆", key=f"u_{orig_idx}", help="Move up", disabled=new_pos == 0):
                    order[new_pos - 1], order[new_pos] = order[new_pos], order[new_pos - 1]
                    st.rerun()
                if c3.button("⬇", key=f"d_{orig_idx}", help="Move down", disabled=new_pos == len(order) - 1):
                    order[new_pos + 1], order[new_pos] = order[new_pos], order[new_pos + 1]
                    st.rerun()
                if is_deleted:
                    if c4.button("♻", key=f"r_{orig_idx}", help="Restore"):
                        deleted.discard(orig_idx)
                        st.rerun()
                else:
                    if c4.button("✖", key=f"x_{orig_idx}", help="Delete"):
                        deleted.add(orig_idx)
                        st.rerun()
                if c5.button("✎", key=f"e_{orig_idx}", help="Edit this page"):
                    st.session_state["edit_current"] = orig_idx
                    st.rerun()

    # ---------------- Editing canvas ----------------
    with right:
        current = st.session_state.get("edit_current", order[0] if order else 0)
        if current in deleted:
            st.warning("This page is marked for deletion. Restore it to edit.")
        else:
            st.subheader(f"Annotate page (original page #{current + 1})")
            page_w_pt, page_h_pt = ops.get_page_size(pdf_bytes, current)
            preview_dpi = 130
            scale = preview_dpi / 72.0
            bg = ops.render_page_preview(pdf_bytes, current, dpi=preview_dpi)

            tool = st.selectbox(
                "Tool",
                ["Freedraw", "Text", "Rectangle (highlight)", "Line", "Image overlay"],
                key="edit_tool",
            )
            color = st.color_picker("Color", value="#ef4444", key="edit_color")
            stroke_width = st.slider("Stroke width", 1, 12, 3, key="edit_stroke")

            text_value = ""
            text_size = 16
            if tool == "Text":
                text_value = st.text_input("Text to add", key="edit_text_value")
                text_size = st.slider("Text size", 8, 72, 16, key="edit_text_size")

            uploaded_image_bytes: bytes | None = None
            if tool == "Image overlay":
                img_file = st.file_uploader(
                    "Choose an image (PNG / JPG)",
                    type=["png", "jpg", "jpeg"],
                    key="edit_image_upload",
                )
                if img_file is not None:
                    uploaded_image_bytes = img_file.getvalue()

            try:
                from streamlit_drawable_canvas import st_canvas
                drawable_ok = True
            except Exception as e:
                drawable_ok = False
                st_canvas = None  # type: ignore
                st.warning(
                    "Drawing canvas component is unavailable. You can still rotate, "
                    "delete, reorder, and save pages."
                )

            if drawable_ok:
                # Map streamlit-drawable-canvas drawing modes
                drawing_mode_map = {
                    "Freedraw": "freedraw",
                    "Text": "point",
                    "Rectangle (highlight)": "rect",
                    "Line": "line",
                    "Image overlay": "point",
                }
                drawing_mode = drawing_mode_map[tool]

                canvas_w = bg.width
                canvas_h = bg.height
                # Limit canvas display size for usability
                max_w = 900
                if canvas_w > max_w:
                    ratio = max_w / canvas_w
                    canvas_w = max_w
                    canvas_h = int(canvas_h * ratio)

                canvas_result = st_canvas(  # type: ignore[misc]
                    fill_color=f"{color}55",
                    stroke_width=stroke_width,
                    stroke_color=color,
                    background_image=bg,
                    height=canvas_h,
                    width=canvas_w,
                    drawing_mode=drawing_mode,
                    update_streamlit=True,
                    key=f"canvas_{current}_{tool}",
                )

                # Convert canvas result -> PDF-coord annotations
                # Canvas pixel scale factor between displayed canvas and PDF points
                px_to_pt = page_w_pt / canvas_w

                if st.button("Apply drawing to page", type="primary"):
                    new_annos = []
                    if canvas_result is not None and canvas_result.json_data is not None:
                        for obj in canvas_result.json_data.get("objects", []):
                            otype = obj.get("type")
                            if otype == "path":
                                # freedraw — list of ['M'/'L'/'Q', x, y, ...]
                                path = obj.get("path", [])
                                pts = []
                                for seg in path:
                                    if len(seg) >= 3:
                                        # last two numbers are x,y (works for M, L, and Q's endpoint)
                                        x = seg[-2] * px_to_pt
                                        y = seg[-1] * px_to_pt
                                        pts.append([x, y])
                                if len(pts) >= 2:
                                    new_annos.append(
                                        {
                                            "type": "draw",
                                            "points": pts,
                                            "color": ops.hex_to_rgb01(color),
                                            "width": stroke_width,
                                        }
                                    )
                            elif otype == "rect":
                                left = obj.get("left", 0) * px_to_pt
                                top = obj.get("top", 0) * px_to_pt
                                w = obj.get("width", 0) * obj.get("scaleX", 1) * px_to_pt
                                h = obj.get("height", 0) * obj.get("scaleY", 1) * px_to_pt
                                new_annos.append(
                                    {
                                        "type": "rect",
                                        "x": left,
                                        "y": top,
                                        "w": w,
                                        "h": h,
                                        "color": ops.hex_to_rgb01(color),
                                        "fill": True,
                                    }
                                )
                            elif otype == "line":
                                x1 = obj.get("x1", 0) * px_to_pt + obj.get("left", 0) * 0
                                y1 = obj.get("y1", 0) * px_to_pt
                                x2 = obj.get("x2", 0) * px_to_pt
                                y2 = obj.get("y2", 0) * px_to_pt
                                new_annos.append(
                                    {
                                        "type": "line",
                                        "x1": x1,
                                        "y1": y1,
                                        "x2": x2,
                                        "y2": y2,
                                        "color": ops.hex_to_rgb01(color),
                                        "width": stroke_width,
                                    }
                                )
                            elif otype == "circle" and tool == "Text" and text_value:
                                # "point" mode produces a small circle marker — use as an anchor
                                x = obj.get("left", 0) * px_to_pt
                                y = obj.get("top", 0) * px_to_pt
                                new_annos.append(
                                    {
                                        "type": "text",
                                        "x": x,
                                        "y": y,
                                        "text": text_value,
                                        "size": text_size,
                                        "color": ops.hex_to_rgb01(color),
                                    }
                                )
                            elif otype == "circle" and tool == "Image overlay" and uploaded_image_bytes:
                                x = obj.get("left", 0) * px_to_pt
                                y = obj.get("top", 0) * px_to_pt
                                # Place a 200x200pt image centered on the click
                                size = 150
                                new_annos.append(
                                    {
                                        "type": "image",
                                        "x": x,
                                        "y": y,
                                        "w": size,
                                        "h": size,
                                        "bytes": uploaded_image_bytes,
                                    }
                                )

                    if new_annos:
                        annotations.setdefault(current, []).extend(new_annos)
                        st.success(f"Added {len(new_annos)} annotation(s) to this page.")
                    else:
                        st.info("Draw something on the canvas first, then click Apply.")

            existing = annotations.get(current, [])
            if existing:
                st.write(f"**Pending annotations on this page: {len(existing)}**")
                if st.button("Clear annotations on this page"):
                    annotations[current] = []
                    st.rerun()

        st.divider()
        if st.button("💾 Save edited PDF", type="primary"):
            with st.status("Building PDF...", expanded=False) as status:
                try:
                    out = ops.apply_edits(
                        pdf_bytes,
                        page_order=order,
                        deleted=deleted,
                        rotations=rotations,
                        annotations=annotations,
                    )
                    status.update(label="Done.", state="complete")
                    st.success("PDF saved.")
                    _show_first_page_preview(out)
                    st.download_button(
                        "Download edited PDF",
                        data=out,
                        file_name=f"{_safe_name(file.name)}_edited.pdf",
                        mime="application/pdf",
                        type="primary",
                    )
                except Exception as e:
                    status.update(label="Failed", state="error")
                    st.error(f"Could not save: {e}")


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------


def main():
    choice = sidebar_navigation()
    if choice == "Home":
        render_home()
    elif choice == "Merge PDF":
        render_merge()
    elif choice == "Split PDF":
        render_split()
    elif choice == "Extract Pages":
        render_extract()
    elif choice == "PDF to JPG":
        render_pdf_to_jpg()
    elif choice == "PDF to Word":
        render_pdf_to_word()
    elif choice == "PDF to PowerPoint":
        render_pdf_to_pptx()
    elif choice == "Edit PDF":
        render_edit()


if __name__ == "__main__":
    main()
